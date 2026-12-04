"""Lab 5 · Ex 5.4 — prove the fix with the regression set, the same way CI will.

data/eval/regressions.jsonl holds every incident saved by replay_fix.py. Run it against
the agent as it was (buggy) and as the fixing PR ships it (fixed), then let the SDK's
compare_runs() say what changed: the incident case must move from failed to passed.

Run from the repo root:   python labs/lab5_traces_replay/verify_fix.py
"""

from __future__ import annotations

import os

from incident_desk import ROOT, build_incident_desk

from fastaiagent import LLMClient
from fastaiagent.eval import LLMJudge, compare_runs, evaluate, gate

REGRESSIONS = ROOT / "data" / "eval" / "regressions.jsonl"
REASONING = os.environ.get("NIMBUS_REASONING", "minimal")

# LLMJudge, not exact match: the wording changes run to run, the facts must not.
JUDGE = LLMJudge(
    name="matches_expected",
    criteria="The reply states the same outcome as the expected answer (same facts; wording may differ).",
    llm=LLMClient(provider="openai", model="gpt-5-mini", **({"reasoning": REASONING} if REASONING else {})),
)

if __name__ == "__main__":
    if not REGRESSIONS.exists() or not REGRESSIONS.read_text().strip():
        raise SystemExit("No regression set yet: run seed_incident.py and replay_fix.py first.")
    runs = {}
    for label, fixed in (("buggy", False), ("fixed", True)):
        res = evaluate(build_incident_desk(fixed=fixed).run, str(REGRESSIONS), scorers=[JUDGE],
                       run_name=f"lab5-regressions-{label}", dataset_name=REGRESSIONS.name)
        runs[label] = res
        print(f"{label:5s}: cases.pass_rate={res.case_pass_rate:.0%}")

    cmp = compare_runs(runs["buggy"].run_id, runs["fixed"].run_id)  # baseline first
    print("\ncompare_runs(buggy → fixed):")
    for line in cmp.describe():
        print("  ", line)

    report = gate(runs["fixed"], fail_under=["cases.pass_rate=1.0"], max_error_rate=0.0)
    print(f"\nGATE on the fixed agent: {report.outcome.upper()}")
    print("Open the Local UI → Evaluate › Eval runs → lab5-regressions-fixed: each case links to its "
          "trace, and the dataset row links back to the incident trace it came from.")
