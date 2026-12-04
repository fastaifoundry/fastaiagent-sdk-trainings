"""Lab 3 · more to try — is a pass luck?

LLMs are stochastic, and LLM judges are too. One green run proves little. Run the same
money cases several times, then let the SDK's compare_runs() show which cases FLIPPED
between identical runs. A case that flips is flaky: don't gate on one run of it.

Run from the repo root:   python labs/lab3_eval/repeat_runs.py  [--n 3]
"""

from __future__ import annotations

import argparse

from desk import build_desk, use_sandbox_ledger
from solution import CASES, SCORERS  # the same scorer stack as the lab

from fastaiagent.eval import Dataset, compare_runs, evaluate

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=3)
    args = parser.parse_args()

    # The money cases: they pin which tools run, with which arguments.
    rows = [r for r in Dataset.from_jsonl(str(CASES)) if r.get("expected_tool_calls") or r.get("expected_trajectory")]
    desk = build_desk()
    run_ids = []
    for i in range(args.n):
        use_sandbox_ledger()  # each run starts clean: one refund per order is enforced
        res = evaluate(desk.run, rows, scorers=SCORERS, concurrency=len(rows), run_name=f"lab3-repeat-{i + 1}")
        run_ids.append(res.run_id)
        print(f"run {i + 1}/{args.n}: cases.pass_rate={res.case_pass_rate:.0%}")

    flaky: set[str] = set()
    for i, run_id in enumerate(run_ids[1:], start=2):
        cmp = compare_runs(run_ids[0], run_id)  # baseline first: the same function CI uses
        print(f"\nrun 1 → run {i}:")
        for line in cmp.describe():
            print("  ", line)
        flaky |= {str(e["a"]["input"]).strip('"') for e in cmp.regressed + cmp.improved}

    print("\nFLAKY (flipped between identical runs):" if flaky else "\nNo case flipped: these passes are not luck (at n=%d)." % args.n)
    for q in sorted(flaky):
        print("  ·", q)
