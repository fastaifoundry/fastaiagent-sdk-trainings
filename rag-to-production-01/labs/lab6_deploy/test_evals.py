"""Lab 6 — CI: refuse to ship an agent that fails the Lab 3 gate.

The SDK's pytest plugin turns every `evaluate_one(...)` call in the session into ONE
persisted eval run, then applies the gate in pytest.ini. A missed threshold fails the
build (exit 1), and the run appears in the Local UI next to your Lab 3 runs.

Run from the repo root:
    pytest labs/lab6_deploy                                              # the gate
    pytest labs/lab6_deploy --eval-run-name main --eval-baseline main    # + no regression vs main
    NIMBUS_BAD_PROMPT=1 pytest labs/lab6_deploy                          # a bad PR: watch it fail
"""

import pytest
from agent import agent, eval_ledger, eval_target
from desk import ROOT, payouts
from scorers import SCORERS

from fastaiagent import Resume
from fastaiagent.eval import Dataset

eval_ledger()  # CI never pays real money, and every run starts from an empty ledger

ROWS = list(Dataset.from_jsonl(ROOT / "data" / "eval" / "cases.jsonl"))
# A refund over $50 pauses for a supervisor BY DESIGN. That is behaviour, not answer
# quality: it gets its own test below instead of counting as an errored eval case.
APPROVAL_CASE = "Please refund my 4K monitor NC-100004, it arrived cracked."
QUALITY_ROWS = [r for r in ROWS if r["input"] != APPROVAL_CASE]


@pytest.mark.parametrize("eval_case", QUALITY_ROWS, ids=[r["input"][:40] for r in QUALITY_ROWS])
def test_quality(eval_case, evaluate_one):
    # assert_pass=False: one case may miss; the aggregate gate in pytest.ini decides.
    evaluate_one(eval_target, scorers=SCORERS, assert_pass=False)


def test_refund_over_limit_waits_for_a_supervisor():
    result = agent.run(APPROVAL_CASE)
    assert result.status == "paused", "a $329 refund must never be issued without approval"
    assert result.pending_interrupt["reason"] == "refund_approval"
    assert payouts("NC-100004") == [], "nothing is paid while the refund waits"

    done = agent.resume(result.execution_id, resume_value=Resume(approved=True, metadata={"reviewer": "ci"}))
    assert done.parsed.refund_status == "issued"
    assert len(payouts("NC-100004")) == 1, "approved once → paid exactly once"
