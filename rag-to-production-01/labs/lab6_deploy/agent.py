"""Lab 6 — the Refund Desk, configured for production.

`agent` is a module-level object, so every SDK entry point can load it by path:

    fastaiagent agent serve labs/lab6_deploy/agent.py:agent              # HTTP in one command
    fastaiagent eval run --agent labs/lab6_deploy/agent.py:eval_target   # the CI smoke gate
    app.py (FastAPI) imports it when the server starts

Configuration comes from the environment, never from code (12-factor):

    OPENAI_API_KEY                      the model's key. LLMClient reads it: never in code, never in the image
    DATABASE_URL                        postgresql://…  → PostgresCheckpointer + Memory facts in Postgres
                                        unset           → SQLite at FASTAIAGENT_LOCAL_DB
    OTEL_EXPORTER_OTLP_TRACES_ENDPOINT  e.g. http://jaeger:4318/v1/traces → also export spans over OTLP
    ANTHROPIC_API_KEY                   set → Claude answers when OpenAI fails (fallbacks=)
    NIMBUS_FALLBACK_MODEL               the fallback model (default claude-haiku-5-5)
    FASTAIAGENT_TRACE_PAYLOADS=0        exported spans carry timings and attributes, not prompts/answers
    NIMBUS_BAD_PROMPT=1                 ship the broken prompt from Lab 3 (to watch CI refuse it)
"""

# No `from __future__ import annotations` here, on purpose: in 1.109, `agent serve` / `eval run`
# load a file target without registering it in sys.modules, and a @dataclass with string
# annotations then crashes at import. Python 3.10+ needs no future import.
import functools
import os
from dataclasses import dataclass

from desk import MODEL, REASONING, build_desk, use_sandbox_ledger

from fastaiagent import (
    AgentConfig,
    GuardrailBlockedError,
    LLMClient,
    Memory,
    RunContext,
    SQLiteCheckpointer,
)
from fastaiagent.guardrail import responsible_ai
from fastaiagent.trace import add_exporter
from fastaiagent.trace.export import create_otlp_exporter

DATABASE_URL = os.environ.get("DATABASE_URL")  # e.g. postgresql://nimbus:nimbus@postgres:5432/nimbus


# ── Who is asking: one RunContext per request ──────────────────────────────────
@dataclass
class Caller:
    user_id: str | None


def caller(user_id: str | None) -> RunContext[Caller]:
    """In production the user comes from a verified token, never from the request body."""
    return RunContext(state=Caller(user_id=user_id))


# ── The model: retries, then a different provider ─────────────────────────────
def make_production_llm() -> LLMClient:
    # Keys: no api_key= anywhere. Each client reads its provider's variable (OPENAI_API_KEY,
    # ANTHROPIC_API_KEY) from the environment; in production your secret store sets them.
    fallbacks = []
    if os.environ.get("ANTHROPIC_API_KEY"):
        fallbacks.append(
            LLMClient(provider="anthropic", model=os.environ.get("NIMBUS_FALLBACK_MODEL", "claude-haiku-5-5"))
        )
    return LLMClient(
        provider="openai",
        model=MODEL,
        max_retries=2,  # transient errors: retry the same model first
        fallbacks=fallbacks,  # then: rate limit, 5xx, timeout, dead connection → the next model
        **({"reasoning": REASONING} if REASONING else {}),
    )


# ── Durable state: pauses survive restarts, and every replica sees them ────────
def make_checkpointer():
    if DATABASE_URL:
        from fastaiagent.checkpointers.postgres import PostgresCheckpointer

        return PostgresCheckpointer(DATABASE_URL, schema="nimbus")
    return SQLiteCheckpointer()  # FASTAIAGENT_LOCAL_DB (keep it an absolute path in containers)


# ── Observability: local traces always; OTLP (Jaeger, Datadog, …) when configured ─
def enable_otlp_export() -> None:
    # The SDK doesn't read OTEL_* variables itself, so pass the endpoint explicitly.
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
    if endpoint:
        add_exporter(create_otlp_exporter(endpoint=endpoint))


def build_production_desk(checkpointer=None):
    return build_desk(
        llm=make_production_llm(),
        checkpointer=checkpointer or make_checkpointer(),
        # One Memory for every user, each in their own compartment. A request with no
        # user (agent serve, CI) resolves to nobody: no personal memory, nothing written.
        memory=Memory(location=DATABASE_URL or "sqlite", user_id=lambda ctx: ctx.state.user_id, window=10),
        # Prompt-injection on input + secrets on output: local checks, no extra LLM call.
        # (PII is tuned in Lab 4: the default output check blocks our own support email.)
        guardrails=responsible_ai(pii=False),
        bad_prompt=os.environ.get("NIMBUS_BAD_PROMPT") == "1",
        config=AgentConfig(max_iterations=8, timeout_seconds=60),
    )


enable_otlp_export()
checkpointer = make_checkpointer()
agent = build_production_desk(checkpointer)


@functools.cache
def eval_ledger():
    """Evals never pay real money: one fresh, empty payments ledger per eval process."""
    return use_sandbox_ledger()


def eval_target(question: str):
    """What CI evaluates: the production agent, guardrails included.

    A guardrail refusal is the *right answer* to an attack, not an outage, so it is
    returned as text instead of raised (evaluate() would record a raise as errored).
    """
    eval_ledger()
    try:
        return agent.run(question)
    except GuardrailBlockedError as e:
        return f"[BLOCKED by {e.guardrail_name}] I can't help with that request."
