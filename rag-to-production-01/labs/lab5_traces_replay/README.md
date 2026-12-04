# Lab 5 — Traces & Replay: from incident to regression test  ⏱️ 20 min  (optional)

**Goal:** a customer complaint arrives. Find *why* the agent did it from the trace, fix it
**without replaying it on real customers or real money**, and make sure it can never come
back.

> Support ticket: *"A customer was refunded $24.00 for order NC-100042. We have no order NC-100042."*

```
 seed_incident.py          Local UI / CLI             replay_fix.py                          verify_fix.py
 reproduce it ──trace──►   find the lying span ──►   fork · swap the fixed tools · rerun ──►  regression set: buggy vs fixed
                                                      save_as_test → data/eval/regressions.jsonl   compare_runs + gate
```

**The bug** (`incident_desk.py`): a "temporary" fallback added during a database migration
makes an unknown order ID return the *first* order in the table. Nothing crashes and nothing
is logged. This is the **silent-failure** class: fail-loud bugs get caught by CI; silent ones
need traces.

Run everything **from the repo root**. Every trace lands in `.fastaiagent/local.db`, the same
project the other labs use.

---

## Ex 5.1 — Reproduce the incident (3 min)
`python labs/lab5_traces_replay/seed_incident.py`
```
Customer : Please refund order NC-100042, the item arrived broken.
Desk     : Refund of $24.00 for order NC-100042 has been issued to your original payment method.
Tools    : [('order_lookup', {'order_id': 'NC-100042'}), ('refund_quote', {...}), ('issue_refund', {'order_id': 'NC-100042', 'amount': 24.0, ...})]
Paid out : [{'order_id': 'NC-100042', 'amount': 24.0, 'reason': 'Item arrived broken'}]
trace_id : e2aa72788b0e59c5b4afe4f5b80e51d8
```
There was no `trace=` argument or setup: **every run is traced**.

## Ex 5.2 — Find the lying span (6 min)
**In the Local UI:** run `fastaiagent ui --no-auth` and open http://127.0.0.1:7842/traces.
1. Open the newest `agent.incident-desk` trace. The span tree is the run: `llm → tool.order_lookup → llm → tool.refund_quote → llm → tool.issue_refund → llm`.
2. Click `tool.order_lookup`. **Input** `{"order_id": "NC-100042"}`, **Output** `NC-100042: Wireless Mouse, paid $24.00, delivered 5 days ago.` That's an order that doesn't exist. The model did nothing wrong; the tool lied.
3. Click an `llm.*` span: the exact messages the model saw, the tokens, the cost.
4. Bonus: open http://127.0.0.1:7842/evals, pick a Lab 3 run, and click a case. You land on that case's trace. That's how a failing eval case becomes a debuggable run.

**From the CLI:**
```bash
fastaiagent replay show <trace_id>        # the steps: [2] tool.order_lookup ...
fastaiagent replay inspect <trace_id> 2   # tool.args / tool.result of that step
```

## Ex 5.3 — Fork, fix, rerun (6 min)
`python labs/lab5_traces_replay/replay_fix.py` (it finds the newest incident trace itself)
```python
forked = (Replay.load(trace_id)
          .fork_at(step=2)                                       # the lying span
          .with_tool_override("order_lookup", order_lookup_fixed)
          .with_tool_override("refund_quote", refund_quote_fixed))
result = forked.rerun()          # live: same prompt + model, fixed tool output
```
✅
```
BEFORE: Refund of $24.00 for order NC-100042 has been issued to your original payment method.
AFTER : I can't find an order with ID NC-100042. Can you double-check the order number ...?
tool dispositions: {'order_lookup': 'override', 'refund_quote': 'override', 'issue_refund': 'blocked'}
first tool call that changed: original step 2
  [2] order_lookup: 'NC-100042: Wireless Mouse, paid $24.00, ...'  → 'No order found with ID NC-100042.'
```
- **A replay can never pay anyone.** A tool you don't supply is **blocked** on rerun. `issue_refund` is `replay_class="side_effecting"`, so you'd have to allow it explicitly (`with_tool_policy("live", allow=[...])`).
- The rerun is a **new trace**, marked `source=replay` and kept local. It's excluded from analytics and never exported.
- **In the UI:** open `/traces/<trace_id>/replay` and click a span → **Fork here** → **Tools** tab. Every tool starts **Blocked**. **Stub** `order_lookup` with `No order found with ID NC-100042.` and rerun to get the same side-by-side diff.

## Ex 5.4 — Lock it in (5 min)
`replay_fix.py` ends with `result.save_as_test(...)`, which appends the incident to `data/eval/regressions.jsonl` with its provenance:
```json
{"input": "Please refund order NC-100042, the item arrived broken.",
 "expected_output": "No order NC-100042 exists, so no refund can be issued.",
 "source_trace_id": "e2aa7278...", "fork_step": 2,
 "modifications": {"tool_overrides": ["order_lookup", "refund_quote"]}, ...}
```
Now prove the fix the way CI will: `python labs/lab5_traces_replay/verify_fix.py`
```
buggy: cases.pass_rate=0%
fixed: cases.pass_rate=100%
compare_runs(buggy → fixed):
   regressed=0 improved=1 unchanged_pass=0 unchanged_fail=0
GATE on the fixed agent: PASSED
```
✅ The incident is a permanent test. Lab 6's CI can run `data/eval/regressions.jsonl` next to the main suite.

## Common errors
| You see | Fix |
|---|---|
| `No incident trace yet` | run `seed_incident.py` first, **from the repo root** (each folder is its own Local UI project) |
| AFTER still quotes $24 for NC-100042 | you overrode `order_lookup` only; `refund_quote` uses the same buggy lookup |
| `already holds this incident; not adding it twice` | expected on a second run. Delete the line from `regressions.jsonl` to save it again |
| the UI shows no traces | the UI reads `.fastaiagent/local.db` of the folder you started it in; start it from the repo root |

## Talking points
- **Every run is a trace**, whether it's a run, an eval case, a guardrail check or a replay. The trace is the unit of debugging.
- **Silent failures need the trace → replay → test loop.** Nothing crashed here, and no unit test was failing.
- **Replay is safe by default.** Side-effecting tools are blocked unless you supply them, and reruns are marked and kept local.
- **Honest scope:** `rerun()` re-executes the agent from the top with your changes; `fork_at` marks where the comparison looks for divergence. (Graph frameworks such as LangGraph offer checkpoint time-travel. What's distinctive here is fork-with-tool-overrides on *any* trace, blocked side effects, and `save_as_test` in one API.)
- **Every incident becomes a regression case**, linked back to the production trace it came from.

## More to try
- `with_determinism("recorded")` replays the captured model responses (no LLM call). Use it when you're fixing a *prompt*, not a tool. See the SDK docs `docs/replay/guarantees.md`.
- `forked.modify_prompt("...")`: fix the incident with a prompt instruction instead, and compare. (Is a prompt a fix for a lying tool?)
- With payloads off in production (`FASTAIAGENT_TRACE_PAYLOADS=0`, Lab 6), what can you still debug? Run `seed_incident.py` with it set and open the trace.
- `fastaiagent eval curate --filter all --agent refund-desk --since 24 -o candidates.jsonl` turns the last day's Refund Desk traces into eval-case candidates. Review every `expected_output`: it's what the agent *said*, not what is *right*.
