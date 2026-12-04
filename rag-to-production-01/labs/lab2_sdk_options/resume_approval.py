"""Lab 2c · Human approval that survives a restart (part 2 of 2: the supervisor decides).

A NEW process loads the paused run from the checkpoint store and resumes it with the
supervisor's decision. `issue_refund` continues right after its `interrupt()`:
approved → pays out; rejected → declines. Resuming the same run twice is refused by the
SDK (AlreadyResumed), so the customer is paid exactly once.

Run from the repo root (after human_approval.py):
    python labs/lab2_sdk_options/resume_approval.py [EXECUTION_ID] [--reject]
With no EXECUTION_ID it resumes the newest pending Lab 2 refund.

The SDK CLI does the same without this script:
    PYTHONPATH=labs/lab2_sdk_options fastaiagent resume EXECUTION_ID --runner human_approval:desk
"""

from __future__ import annotations

import argparse

from desk import payouts, show
from human_approval import ORDER, desk  # the same agent definition; also selects the demo ledger

from fastaiagent import AlreadyResumed, Resume, SQLiteCheckpointer


def newest_lab2_pause() -> str:
    pending = [
        p for p in SQLiteCheckpointer().list_pending_interrupts() if p.execution_id.startswith("lab2-refund-")
    ]
    if not pending:
        raise SystemExit("No pending Lab 2 refund. Run human_approval.py first.")
    return max(pending, key=lambda p: p.created_at).execution_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("execution_id", nargs="?")
    parser.add_argument("--reject", action="store_true", help="decline the refund instead")
    args = parser.parse_args()
    execution_id = args.execution_id or newest_lab2_pause()

    decision = Resume(approved=not args.reject, metadata={"approver": "supervisor-sam"})
    print(f"Resuming {execution_id} with approved={decision.approved} …")
    try:
        result = desk.resume(execution_id, resume_value=decision)
        show(result)
    except AlreadyResumed as exc:  # another process (or click) resumed it first
        print(f"  AlreadyResumed: {exc}")
    print(f"payouts for {ORDER} = {payouts(ORDER)}")

    print("\nA second resume of the same run (a double-click, a retried webhook):")
    try:
        desk.resume(execution_id, resume_value=decision)
    except AlreadyResumed as exc:
        print(f"  AlreadyResumed: {exc}")
    print(f"payouts for {ORDER} = {len(payouts(ORDER))}   ← exactly once")
