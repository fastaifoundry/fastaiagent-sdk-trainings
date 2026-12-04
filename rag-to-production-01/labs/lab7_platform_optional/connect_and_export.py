"""Lab 7 (optional) — connect the Refund Desk to the FastAIAgent Platform.

Same agent, same code. One call, fa.connect(), and:
  · the agent registers itself in the console (prompt, model, tools, guardrails)
  · every run's trace is exported to the platform (local SQLite stays the store + buffer)
  · a gated eval run's VERDICT is reported: metadata only, case text never leaves

Needs FASTAIAGENT_API_KEY and FASTAIAGENT_TARGET (your program address, shown when you
create the key in the console). Run from the repo root:
    python labs/lab7_platform_optional/connect_and_export.py
"""

import os
import sys

from desk import build_desk, use_sandbox_ledger

import fastaiagent as fa
from fastaiagent.eval import Dataset, evaluate, gate, record_gate_result
from fastaiagent.eval.builtins import Contains

QUESTIONS = [
    "How many days do I have to request a refund?",
    "My mouse NC-100001 arrived broken. How much would I get back?",
]
CASES = [
    {"input": "How many days do I have to request a refund?", "expected": "30 days"},
    {"input": "Are digital products refundable?", "expected": "non-refundable"},
    {"input": "My mouse NC-100001 arrived broken. How much would I get back?", "expected": "24.00"},
]
GATE = {"fail_under": ["contains=1.0"], "max_error_rate": 0.0}


def main() -> int:
    if not (os.environ.get("FASTAIAGENT_API_KEY") and os.environ.get("FASTAIAGENT_TARGET")):
        print("Set FASTAIAGENT_API_KEY and FASTAIAGENT_TARGET (console → Settings → API Keys). Skipping.")
        return 0

    # 1. Connect once, before any agent runs. Nothing else in your code changes.
    fa.connect(api_key=os.environ["FASTAIAGENT_API_KEY"], project=os.environ.get("FASTAIAGENT_PROJECT"))

    desk = build_desk()
    pushed = desk.push()  # explicit registration (CI/deploy); a first run would also auto-register
    print(f"registered: {pushed.name} v{pushed.version} → {pushed.url}")

    # 2. Runs: their traces are exported in the background, never blocking the agent.
    use_sandbox_ledger()
    for q in QUESTIONS:
        r = desk.run(q)
        print(f"run: {q[:50]:50s} → {r.parsed.refund_status if r.parsed else '?':>8s}  trace={r.trace_id}")

    # 3. A gated eval run: the verdict becomes evidence the org can see.
    results = evaluate(desk.run, Dataset.from_list(CASES), scorers=[Contains()], run_name="lab7-platform", agent_name=desk.name)
    report = gate(results, **GATE)
    record_gate_result(
        results.run_id,
        gate_outcome=report.outcome,
        thresholds={f"{c.threshold.metric}.{c.threshold.field}": c.threshold.minimum for c in report.checks},
        report=report,
    )
    print(f"eval: {results.case_pass_rate:.0%} of cases passed · gate {report.outcome.upper()} · run_id={results.run_id}")

    fa.disconnect()  # flushes the trace and verdict exporters
    print("\nPreview exactly what left this machine:  fastaiagent eval export --dry-run --limit 1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
