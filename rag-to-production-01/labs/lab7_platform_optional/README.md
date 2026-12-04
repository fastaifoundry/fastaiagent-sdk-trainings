# Lab 7 (optional) — Connect to the FastAIAgent Platform  ⏱️ 5–10 min

**Goal:** see what one line, `fa.connect(...)`, adds to the agent you already shipped:
a console entry for the agent, every production trace in one place, and your CI verdicts as
evidence the whole org can see. **Your agent code does not change.**

```
  your process                                   FastAIAgent Platform
  ───────────                                    ────────────────────
  fa.connect(api_key, target)  ───────────────►  session: auth, policy, export
  desk.push()  /  first run    ── definition ─►  console: refund-desk v1 (prompt, model, tools, guardrails)
  desk.run(...) ──► local SQLite ── traces ───►  trace dashboard (buffered + retried; local stays the source of truth)
  evaluate → gate → record_gate_result ─ verdict ─►  "which agents passed their gates this week?"
                                                   (metadata only: no inputs, no answers)
```

Everything works **without** the platform: local-first, platform-optional. When the platform is
unreachable, traces and verdicts queue locally and are sent later. No run ever fails because the platform is down.

## Steps
1. In the console: **Settings → API Keys → Create key**. Copy the key (`fa_k_…`) and your **program
   address** (`https://<label>-dev.api.fastaiagent.net`).
2. In your terminal (never in code):
   ```bash
   export FASTAIAGENT_API_KEY=fa_k_...
   export FASTAIAGENT_TARGET=https://<label>-dev.api.fastaiagent.net
   ```
3. Run it from the repo root:
   ```bash
   python labs/lab7_platform_optional/connect_and_export.py
   ```
4. Preview exactly what left your machine for the eval run:
   ```bash
   fastaiagent eval export --dry-run --limit 1
   ```

## ✅ You should see
```
registered: refund-desk v1 → https://…/agents/<agent_id>
run: How many days do I have to request a refund?       →     none  trace=ee3509b5…
run: My mouse NC-100001 arrived broken. How much would  →   quoted  trace=92443f60…
eval: 100% of cases passed · gate PASSED · run_id=42f8c589…
```
Open the URL: the agent's prompt, model, tools and guardrails, read-only (`managed_by=sdk`).
Its two runs are in the trace dashboard, and the eval verdict is under the agent's evidence.
The dry run shows the verdict payload: pass/fail counts, thresholds, per-case verdicts, git SHA
and branch, and each case's `trace_id`. It has **no inputs and no outputs**.

*Verified on 2026-12-04 against a FastAIAgent platform instance with `fastaiagent==1.109.0`.
Without the two environment variables the script prints a hint and exits 0.*

## The code that matters
```python
import fastaiagent as fa
fa.connect(api_key=os.environ["FASTAIAGENT_API_KEY"])   # target from FASTAIAGENT_TARGET
desk = build_desk()                                     # the same agent as every other lab
desk.push()                                             # or let the first run auto-register it
desk.run("...")                                         # trace exported in the background
report = gate(results, fail_under=[...])                # your Lab 3 gate
record_gate_result(results.run_id, gate_outcome=report.outcome, ...)   # → evidence
```
In CI you don't call `record_gate_result` yourself: `fastaiagent eval run` and the pytest
plugin (Lab 6) record every gated run's verdict, and a connected process exports it.

## Production: connect the Lab 6 service
Add one block to `app.py`'s `lifespan`, before the agent is built:
```python
if os.environ.get("FASTAIAGENT_API_KEY"):
    fa.connect(api_key=os.environ["FASTAIAGENT_API_KEY"])   # FASTAIAGENT_TARGET from the env
```
Keep `FASTAIAGENT_TRACE_PAYLOADS=0` if prompts and answers must not leave your network.
Spans still carry timings, tokens, cost, tool names and guardrail outcomes.

## Talking points
- **Local-first.** Every lab you did today ran with no platform at all. Connecting changes *where data goes*, not your code.
- **Evidence, not coercion.** The platform can flag an agent with no eval verdicts; it can't force your data out (`connect(export_evals=False)` is final).
- **One agent definition.** The console shows what the code says (read-only), so nobody edits production behind the repo's back.
