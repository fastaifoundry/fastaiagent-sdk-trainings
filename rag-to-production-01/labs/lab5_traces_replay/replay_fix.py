"""Lab 5 · Ex 5.3 + 5.4 — fork the incident trace, swap in the fix, rerun, lock it in.

    Replay.load(trace)           the exact run the customer saw, from local traces
      .fork_at(step)             the span where it went wrong (the lying tool result)
      .with_tool_override(...)   the fixed tools; every tool you don't supply is BLOCKED
      .rerun()                   live: the same prompt + model re-ingests the fixed tool output
    result.save_as_test(...)     the incident becomes a permanent regression case

Run from the repo root (after seed_incident.py):   python labs/lab5_traces_replay/replay_fix.py [trace_id]
"""

from __future__ import annotations

import sys

from incident_desk import INCIDENT_QUESTION, ROOT, order_lookup_fixed, refund_quote_fixed

from fastaiagent.trace.replay import Replay
from fastaiagent.trace.storage import TraceStore

REGRESSIONS = ROOT / "data" / "eval" / "regressions.jsonl"


def latest_incident_trace() -> str:
    """The newest production (non-replay, non-eval) trace of the incident desk."""
    traces = TraceStore.default().list_traces(agent_name="incident-desk", exclude_sources=True, limit=1)
    if not traces:
        raise SystemExit("No incident trace yet: run  python labs/lab5_traces_replay/seed_incident.py  first.")
    return traces[0].trace_id


if __name__ == "__main__":
    trace_id = sys.argv[1] if len(sys.argv) > 1 else latest_incident_trace()

    # ── Ex 5.3a · Analyze: walk the spans, find the smoking gun ────────────────
    replay = Replay.load(trace_id)
    print(replay.summary())
    lying_step = None
    for step in replay.step_through():
        if step.span_name == "tool.order_lookup":
            print(f"\n[{step.step}] {step.span_name}  args={step.attributes.get('tool.args')}")
            print(f"    result: {step.attributes.get('tool.result')}   ← an order that does not exist")
            lying_step = step.step
            break

    # ── Ex 5.3b · Fork at that step, swap in the fixed tools, rerun live ───────
    forked = (
        replay.fork_at(step=lying_step)
        .with_tool_override("order_lookup", order_lookup_fixed)
        .with_tool_override("refund_quote", refund_quote_fixed)
        # issue_refund is NOT supplied → blocked on rerun: a replay can never pay anyone.
    )
    result = forked.rerun()
    print(f"\nBEFORE: {result.original_output}")
    print(f"AFTER : {result.new_output}")
    print(f"tool dispositions: {result.tool_dispositions}   blocked calls: {result.blocked_tool_calls}")

    comparison = forked.compare(result)
    print(f"\nfirst tool call that changed: original step {comparison.tools_diverged_at}")
    for d in comparison.tool_diffs:
        print(f"  [{d.original_step}] {d.name}: {d.original_result!r}\n      → {d.new_result!r}")
    print(f"rerun trace: {result.trace_id}  (marked source=replay, kept local)")

    # ── Ex 5.4 · Lock it in: the incident becomes a regression case forever ────
    already = REGRESSIONS.exists() and INCIDENT_QUESTION in REGRESSIONS.read_text()
    if already:
        print(f"\n{REGRESSIONS.relative_to(ROOT)} already holds this incident; not adding it twice.")
        raise SystemExit(0)
    result.save_as_test(
        str(REGRESSIONS),
        input=INCIDENT_QUESTION,
        expected_output="No order NC-100042 exists, so no refund can be issued.",
        source_trace_id=trace_id,  # provenance: the Local UI links the case back to the incident
        fork_step=lying_step,
        modifications={"tool_overrides": ["order_lookup", "refund_quote"]},
    )
    print(f"\nSaved a regression case to {REGRESSIONS.relative_to(ROOT)}")
    print("Next: python labs/lab5_traces_replay/verify_fix.py")
