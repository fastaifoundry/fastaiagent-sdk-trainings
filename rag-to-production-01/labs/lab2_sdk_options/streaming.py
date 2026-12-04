"""Lab 2b · Streaming: show progress while the agent works.

`agent.astream(...)` yields typed events instead of one final result:

    ToolCallStart / ToolCallEnd   the agent is calling a tool (with its arguments)
    PartialOutput                 the typed DeskReply so far, as it forms
    TextDelta                     raw text tokens (for a typed agent: the JSON being written)
    Paused                        the run paused for approval: always the LAST event
    StreamDone                    the run finished

Run from the repo root:   python labs/lab2_sdk_options/streaming.py
"""

from __future__ import annotations

import asyncio
import time

from desk import build_desk, use_sandbox_ledger

from fastaiagent import Paused, PartialOutput, Resume
from fastaiagent.llm.stream import StreamDone, ToolCallEnd, ToolCallStart


async def stream(desk, question: str) -> Paused | None:
    print(f"\nCustomer: {question}")
    started, first, answer, paused = time.perf_counter(), None, "", None
    async for event in desk.astream(question):
        if isinstance(event, ToolCallStart):
            print(f"  → calling {event.tool_name} …")
        elif isinstance(event, ToolCallEnd):
            print(f"    {event.tool_name}({event.arguments})")
        elif isinstance(event, PartialOutput) and isinstance(event.data, dict):
            text = event.data.get("answer") or ""
            if text.startswith(answer) and len(text) > len(answer):  # print only what's new
                if not answer:
                    first = time.perf_counter() - started
                    print("  Desk: ", end="")
                print(text[len(answer):], end="", flush=True)
                answer = text
        elif isinstance(event, Paused):
            paused = event
            print(f"  ⏸  Paused: {event.reason} {event.context}  (execution_id={event.execution_id})")
        elif isinstance(event, StreamDone):
            print()
    total = time.perf_counter() - started
    if first is not None:
        print(f"  [first words of the answer after {first:.1f}s; finished after {total:.1f}s]")
    return paused


async def main() -> None:
    use_sandbox_ledger()  # a demo: never touch the real payments ledger
    desk = build_desk()
    await stream(desk, "My USB-C hub NC-100003 works fine but I don't need it. How much would I get back?")

    # A refund over $50: the stream ends with a Paused event instead of StreamDone.
    paused = await stream(desk, "Please refund my 4K monitor NC-100004, it arrived cracked.")
    if paused:
        # Don't leave the demo pause lying around: decline it (Lab 2c does approvals properly).
        result = await desk.aresume(paused.execution_id, resume_value=Resume(approved=False))
        print(f"  (demo cleanup) declined → refund_status={result.parsed.refund_status if result.parsed else '?'}")


if __name__ == "__main__":
    asyncio.run(main())
