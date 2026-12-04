"""Lab 2c · Human approval that survives a restart (part 1 of 2: the pause).

A refund over $50 calls `fa.interrupt(...)` inside `issue_refund` (see desk.py). The run
PAUSES: its state is checkpointed to SQLite, this process exits, and nothing is paid.
A supervisor approves later, from another process (resume_approval.py, or the SDK CLI).

Run from the repo root:
    python labs/lab2_sdk_options/human_approval.py         # pauses, prints the execution_id
    fastaiagent list-pending                                # the pause, as the SDK sees it
    python labs/lab2_sdk_options/resume_approval.py         # approve in a NEW process → paid once
"""

from __future__ import annotations

import os
import uuid

from desk import ROOT, build_desk, payouts, show

# This demo keeps its own payments ledger, so you can re-run it as often as you like
# ("each order can be refunded only once" is enforced by issue_refund).
# Set at import time: resume_approval.py and `fastaiagent resume` import this module too.
DEMO_LEDGER = ROOT / ".nimbus" / "lab2_approval_payouts.jsonl"
os.environ["NIMBUS_LEDGER"] = str(DEMO_LEDGER)

# Module level, so `fastaiagent resume --runner human_approval:desk` can import it.
desk = build_desk()  # SQLiteCheckpointer: every pause is saved to .fastaiagent/local.db

ORDER = "NC-100004"  # the $329 4K monitor: over the $50 approval limit
REQUEST = f"Please refund my 4K monitor {ORDER}, it arrived cracked."

if __name__ == "__main__":
    DEMO_LEDGER.unlink(missing_ok=True)  # a fresh demo: nothing paid yet
    execution_id = f"lab2-refund-{ORDER}-{uuid.uuid4().hex[:6]}"  # name it so you can find it

    print(f"Customer: {REQUEST}")
    result = desk.run(REQUEST, execution_id=execution_id)
    show(result)

    print(f"\nstatus           = {result.status}")
    print(f"pending_interrupt = {result.pending_interrupt}")
    print(f"payouts for {ORDER} = {payouts(ORDER)}   ← nothing is paid while it waits")
    print(
        "\nThis process can exit now: the pause lives in the checkpoint store, not in memory.\n"
        "Next:\n"
        "  fastaiagent list-pending\n"
        f"  python labs/lab2_sdk_options/resume_approval.py {result.execution_id}            # approve\n"
        f"  python labs/lab2_sdk_options/resume_approval.py {result.execution_id} --reject   # or decline"
    )
