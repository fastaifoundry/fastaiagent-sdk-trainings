"""Lab 5 · Ex 5.1 — reproduce the incident and capture its trace.

Support ticket: "A customer was refunded for order NC-100042. We have no order NC-100042."
Reproduce it: same question, same agent. The trace is captured automatically.

Run from the repo root:   python labs/lab5_traces_replay/seed_incident.py
"""

from __future__ import annotations

from incident_desk import INCIDENT_QUESTION as QUESTION
from incident_desk import ORDERS, PAYOUTS, build_incident_desk

if __name__ == "__main__":
    print(f"Orders that exist: {', '.join(ORDERS)}   (no NC-100042)\n")
    desk = build_incident_desk()
    result = desk.run(QUESTION)  # every run is traced automatically
    print(f"Customer : {QUESTION}")
    print(f"Desk     : {result.output}")
    print(f"Tools    : {[(tc['tool_name'], tc['arguments']) for tc in result.tool_calls]}")
    print(f"Paid out : {PAYOUTS}")
    print(f"\ntrace_id : {result.trace_id}")
    print("\nNext:  fastaiagent ui --no-auth   → Traces → agent.incident-desk   (find the lying span)")
    print(f"  or:  fastaiagent replay show {result.trace_id}")
    print("then:  python labs/lab5_traces_replay/replay_fix.py")
