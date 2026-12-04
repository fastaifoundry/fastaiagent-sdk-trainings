"""Lab 2e · Keep a run inside its limits: middleware, budgets, timeouts, cancel.

Every production agent needs hard limits, set in code and not in the prompt:

    ToolBudget(max_calls=N)            middleware: at most N tool calls per run
    RedactPII()                        middleware: the model never sees card numbers, emails, …
    AgentConfig(max_cost_usd=...)      a spend budget: the run ends cleanly (stop_reason)
    AgentConfig(timeout_seconds=...)   a wall clock: raises AgentTimeoutError
    agent.cancel(execution_id)         stop a run in progress, from anywhere

Run from the repo root:   python labs/lab2_sdk_options/middleware_and_limits.py
"""

from __future__ import annotations

import asyncio
import json

from desk import build_desk, use_sandbox_ledger

from fastaiagent import AgentConfig, AgentTimeoutError, RedactPII, ToolBudget, TraceStore

MANY_TOOLS = "Quote refunds for NC-100001 (broken), NC-100003 and NC-100004 (cracked), and tell me the total."


def answer(result) -> str:
    return result.parsed.answer if result.parsed else str(result.output)


def tool_budget() -> None:
    print("── ToolBudget(max_calls=2): the agent wants 3+ tool calls")
    desk = build_desk(middleware=[ToolBudget(max_calls=2, message="Tool budget reached: escalate to a human.")])
    result = desk.run(MANY_TOOLS)
    ran = [tc["tool_name"] for tc in result.tool_calls if "output" in tc]
    blocked = [tc["tool_name"] for tc in result.tool_calls if "output" not in tc]
    print(f"  tools run   : {ran}   blocked: {blocked}")
    print(f"  stop_reason : {result.stop_reason!r}")
    print(f"  output      : {answer(result)[:120]}")


def redact_pii() -> None:
    print("\n── RedactPII(): PII never reaches the model provider")
    desk = build_desk(middleware=[RedactPII()])
    question = "My order is NC-100001 and my email is alice@example.com. What email did I give you? Just the email."
    result = desk.run(question)
    # What did the model actually receive? Read it from the run's trace (the Local UI shows the same).
    trace = TraceStore.default().get_trace(result.trace_id)
    llm_span = next(s for s in trace.spans if s.name.startswith("llm."))
    sent = json.loads(llm_span.attributes["gen_ai.request.messages"])
    print(f"  customer typed : {question}")
    print(f"  model received : {[m['content'] for m in sent if m['role'] == 'user'][0]}")
    print(f"  output         : {answer(result)[:120]}")


def cost_budget() -> None:
    print("\n── AgentConfig(max_cost_usd=0.0001): a spend budget per run (checked after each model call)")
    desk = build_desk(config=AgentConfig(max_iterations=8, max_cost_usd=0.0001))
    result = desk.run(MANY_TOOLS)
    print(f"  spent       : ${result.cost:.6f}")
    print(f"  stop_reason : {result.stop_reason!r}")
    print(f"  output      : {answer(result)[:120]}")


def timeout() -> None:
    print("\n── AgentConfig(timeout_seconds=2): a wall clock per run")
    desk = build_desk(config=AgentConfig(max_iterations=8, timeout_seconds=2))
    try:
        desk.run(MANY_TOOLS)
        print("  finished inside 2 s")
    except AgentTimeoutError as exc:
        print(f"  AgentTimeoutError: {exc}")


async def cancel() -> None:
    print("\n── desk.cancel(execution_id): stop a run in progress (a customer hung up)")
    desk = build_desk()
    task = asyncio.create_task(desk.arun(MANY_TOOLS, execution_id="lab2-cancel-demo"))
    await asyncio.sleep(1.5)
    print(f"  cancel('lab2-cancel-demo') -> {desk.cancel('lab2-cancel-demo')}")
    result = await task
    print(f"  status      : {result.status!r}   stop_reason={result.stop_reason!r}")


if __name__ == "__main__":
    use_sandbox_ledger()  # a demo: never touch the real payments ledger
    tool_budget()
    redact_pii()
    cost_budget()
    timeout()
    asyncio.run(cancel())
