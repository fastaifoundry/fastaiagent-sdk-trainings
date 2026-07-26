# Facilitator Run-of-Show — 3.5 hours

Timings assume ~30 students on laptops, each with their own key. Every lab has a
`solution.py` you can project if the room gets stuck. Keep the Local UI open on the
projector from Lab 4 onward — it's the through-line.

**Before you start:** have students complete [SETUP.md](SETUP.md) *in advance*. Spend the
first 5 minutes confirming the Lab 1 smoke test passes for everyone — resolve key issues now,
not mid-lab.

---

## Opening (0:00–0:10)
- The promise: *by the end you'll have built a real support agent, split it into a team, and proven it works — all on your laptop.*
- The one mental model (put on screen):
  `Agent = LLM + system_prompt + tools`; `result = agent.run(...)`.
- Name the three gotchas up front so they don't derail labs: **`system_prompt`** not `instructions`; **no `Runner`**; **`@tool()`** needs parentheses.

## Act 1 — Build ONE support agent (0:10–1:30)

### Lab 1 · Hello agent + tool (0:10–0:35)
- Concept: an agent *decides* to call a tool; you don't call it yourself.
- Watch for: students writing `@tool` without `()` → `'function' object has no attribute 'to_dict'`. This is deliberate teaching — point at the gotcha slide.
- ✅ Everyone sees `Tools: ['order_status']`. Have them **save the trace id**.

### Lab 2 · Knowledge base / RAG (0:35–1:00)
- Concept: the agent was *guessing* policy in Lab 1; now it *retrieves* facts. "Behavior lives in your data."
- Punchline line to say aloud: **"a knowledge base is just a tool"** → `kb.as_tool()`.
- ✅ Refund answer says **30 days**; order question still uses `order_status`. The LLM picks per question.

### Lab 3 · Structured output + guardrail (1:00–1:25)
- Concept 1: typed `result.parsed` so *downstream code* can route (not humans reading text).
- Concept 2: a guardrail is a runtime safety net that **raises** on violation.
- The guardrail block is deterministic (the agent surfaces the KB's support email → `no_pii` blocks). Use it to discuss **false positives / tuning** — guardrails are literal.
- ✅ `BLOCKED by no_pii guardrail ✅ → PII detected: email`.

### Buffer / stragglers (1:25–1:30)

## ☕ Break (1:30–1:45)

## Act 2a — See inside + go multi-agent (1:45–2:50)

### Lab 4 · Local UI (1:45–2:15)
- Run `python seed_ui.py` first (generates 5 varied traces incl. a guardrail block), then `fastaiagent ui` **from the lab4 folder**.
- Drive it on the projector: `/traces` → open a trace → **span tree** (prompt → LLM → tool → answer, with timing/tokens/cost). Then `/agents` → Dependencies, and `/guardrails` → the blocked email.
- Message: *this is your debugging surface for the rest of the day — no more print().*
- Classroom tip: `fastaiagent ui --no-auth` to skip the login.

### Lab 5 · Supervisor + Worker team (2:15–2:50)
- Concept: split a bloated single agent into focused workers; a supervisor delegates and merges.
- The demo question needs **both** workers → `['delegate_to_support', 'delegate_to_billing']`.
- Optional 5-min flourish: `build_app(runners=[supervisor])` → show the team topology graph at `/workflows/supervisor/customer-service`.
- Aside: **Supervisor** (delegate down) vs **Swarm** (hand off sideways) — same ergonomics.

## Act 2b — Prove it works (2:50–3:20)

### Lab 6 · Evaluation (2:50–3:20)
- Concept: "it worked when I tried it" isn't a test. `Dataset` + `scorers` → pass rate; wire into CI.
- Run it (100% green), then **make it fail on purpose** (add a Moon-shipping case, or break the prompt) and re-run so they *feel* the eval catch a regression.
- Show the run in the UI `/evals` with per-case click-through to the trace.

## Wrap + Q&A (3:20–3:30)
- Recap the arc: build → ground → guard → observe → scale → prove.
- Tease what a day couldn't fit: **Agent Replay**, **durable/HITL agents**, the **optimize** loop.
- Point them at the numbered `examples/` and the docs.

---

## If you're running behind
- Drop the Lab 5 topology-graph flourish and the Lab 6 "make it fail" detour first.
- Labs 1–2 are non-negotiable; Lab 4 (UI) and Lab 6 (eval) are the headline payoffs — protect them.

## Common failure modes (and the one-line fix)
| Seen in room | Fix |
|---|---|
| `@tool` AttributeError | add the `()` → `@tool()` |
| KB answers look stale after editing a `.md` | `rm -rf /tmp/nimbus-kb` and re-run (it's persisted) |
| UI shows no traces | run the lab from the *same folder* you launch `fastaiagent ui` in (per-folder `local.db`) |
| 401 / no key | `export OPENAI_API_KEY=...` in the active terminal |
