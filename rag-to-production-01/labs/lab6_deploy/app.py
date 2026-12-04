"""Lab 6 — the Refund Desk as a production HTTP service (FastAPI).

`fastaiagent agent serve agent.py:agent` gives you /run, /resume, /health in one command, and
answers 422 for a guardrail block and 504 for a timeout. This file is what you "eject" to when
you need more: your own routes, a user on every request, an approvals inbox, a readiness probe:

    POST /chat                    → 200 reply · 202 waiting for approval · 422 blocked · 504 timeout · 503 model down
    GET  /approvals               → the refunds waiting for a supervisor
    POST /approvals/{execution_id}→ approve / decline; the paused run resumes (in ANY process)
    GET  /healthz                 → liveness: the process is up
    GET  /readyz                  → readiness: KB indexed, state store reachable, model key present

Run from the repo root:
    uvicorn --app-dir labs/lab6_deploy app:app --port 8000
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from fastaiagent import AgentTimeoutError, AlreadyResumed, GuardrailBlockedError, Resume
from fastaiagent._internal.errors import LLMProviderError  # not exported publicly as of 1.110


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build once per process: the KB index, the embedding model and the LLM client
    # are loaded here, not on every request.
    import agent as production

    app.state.agent = production.agent
    app.state.checkpointer = production.checkpointer
    app.state.caller = production.caller
    from desk import load_kb

    app.state.kb_chunks = load_kb().status()["chunk_count"]
    yield


app = FastAPI(title="NimbusCart Refund Desk", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)  # FastAPI answers 422 for anything else


class Decision(BaseModel):
    approved: bool
    reviewer: str = Field(min_length=1)


def _reply(result) -> dict[str, Any]:
    return {
        "status": "completed",
        "reply": result.parsed.model_dump() if result.parsed else None,
        "execution_id": result.execution_id,
        "trace_id": result.trace_id,
        "latency_ms": result.latency_ms,
    }


async def _answer(coro) -> JSONResponse:
    """Map what the agent did to the HTTP status a client can act on."""
    try:
        result = await coro
    except GuardrailBlockedError as e:  # the request itself is unacceptable
        return JSONResponse(status_code=422, content={"error": "blocked", "guardrail": e.guardrail_name})
    except AgentTimeoutError:  # AgentConfig(timeout_seconds=...) ran out
        return JSONResponse(status_code=504, content={"error": "timeout"})
    except (LLMProviderError, httpx.TransportError):  # every model, fallbacks included, failed
        # (as of 1.110, a refused connection is raised as a raw httpx error, not LLMProviderError)
        return JSONResponse(status_code=503, content={"error": "model unavailable, retry later"})
    if result.status == "paused":  # accepted, but a human has to decide
        p = result.pending_interrupt or {}
        return JSONResponse(
            status_code=202,
            content={
                "status": "pending_approval",
                "execution_id": result.execution_id,
                "reason": p.get("reason"),
                "context": p.get("context"),
                "decide": f"POST /approvals/{result.execution_id}",
            },
        )
    return JSONResponse(status_code=200, content=_reply(result))


@app.post("/chat")
async def chat(req: ChatRequest, x_user_id: str | None = Header(default=None)) -> JSONResponse:
    # One RunContext per request: Memory and tools see *this* user, never the last one.
    return await _answer(app.state.agent.arun(req.message, context=app.state.caller(x_user_id)))


@app.get("/approvals")
async def pending_approvals() -> list[dict[str, Any]]:
    pending = app.state.checkpointer.list_pending_interrupts(limit=50)
    return [
        {"execution_id": p.execution_id, "reason": p.reason, "context": p.context, "since": str(p.created_at)}
        for p in pending
    ]


@app.post("/approvals/{execution_id}")
async def decide(execution_id: str, decision: Decision) -> JSONResponse:
    try:
        return await _answer(
            app.state.agent.aresume(
                execution_id,
                resume_value=Resume(approved=decision.approved, metadata={"reviewer": decision.reviewer}),
            )
        )
    except AlreadyResumed as e:  # a second click, or another replica got there first
        raise HTTPException(409, str(e)) from e


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}  # liveness: never touch dependencies here, or a DB blip restarts every pod


@app.get("/readyz")
async def readyz() -> JSONResponse:
    checks: dict[str, Any] = {"kb_chunks": app.state.kb_chunks, "model_key": bool(os.environ.get("OPENAI_API_KEY"))}
    try:
        app.state.checkpointer.list_pending_interrupts(limit=1)
        checks["state_store"] = "ok"
    except Exception as e:  # noqa: BLE001 - any failure means "don't send me traffic"
        checks["state_store"] = f"error: {type(e).__name__}"
    ready = checks["kb_chunks"] > 0 and checks["model_key"] and checks["state_store"] == "ok"
    return JSONResponse(status_code=200 if ready else 503, content={"ready": ready, **checks})
