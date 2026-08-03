# Facilitator Run-of-Show — ~4 hours

Timings assume ~30 students on laptops, each with their own key. Every lab has a
`solution.py` you can project if the room gets stuck. Keep the Local UI open on the
projector from the Local UI lab onward — it's the through-line.

**Before you start:** have students complete [SETUP.md](SETUP.md) *in advance*. Spend the
first 5 minutes confirming the Lab 1 smoke test passes for everyone — resolve key issues now,
not mid-lab.

---

## Opening (0:00–0:10)
- The promise: *by the end you'll have built a real support agent, understood how RAG works under the hood, split it into a team, and proven it works — all on your laptop.*
- The one mental model (put on screen): `Agent = LLM + system_prompt + tools`; `result = agent.run(...)`.
- Name the three gotchas up front so they don't derail labs: **`system_prompt`** not `instructions`; **no `Runner`**; **`@tool()`** needs parentheses.

## Act 1 — Build & ground ONE support agent (0:10–1:30)

### Lab 1 · Hello agent + tool (0:10–0:35)
- Concept: an agent *decides* to call a tool; you don't call it yourself.
- Watch for: students writing `@tool` without `()` → `'function' object has no attribute 'to_dict'`. This is deliberate teaching — point at the gotcha slide.
- ✅ Everyone sees `Tools: ['order_status']`. Have them **save the trace id**.

### RAG from scratch → LocalKB (0:35–1:10)  ⭐ the new deep-dive
- Concept: in Lab 1 the agent *guessed* policy answers. RAG makes it *retrieve* facts first.
- Walk the **four stages** on screen (use the four infographic slides): **index → retrieve → augment → generate**.
- **Act A** (`solution.py`): raw ChromaDB + real embeddings, every stage a visible line. ✅ ~21 chunks → 1536-dim vectors → 3 retrieved chunks → grounded answer.
- **Act B** — the marriage: the *same* Chroma + *same* embedder via `LocalKB` in ~3 lines. Say it aloud: **"LocalKB isn't magic — it's this exact pipeline with the boring parts folded away."**
- This is the antidote to "KB is a mysterious internal term." Protect it — it's why the rest of RAG makes sense.
- **Optional coda** (`evaluate_rag.py`, ~10 min if time allows): score the RAG with Faithfulness/AnswerRelevancy (generation) + ContextPrecision/Recall (retrieval) — shows students *which half* of RAG fails. Great to demo live even if they don't run it.

### LocalKB as an agent tool (1:10–1:30)
- Now collapse even retrieval+augmentation+generation: hand the agent `kb.as_tool()`.
- Punchline: **"a knowledge base is just a tool."** ✅ Refund answer says **30 days**; order question still uses `order_status`. The LLM picks per question.

## ☕ Break (1:30–1:45)

## Act 2 — Harden, observe, scale, prove (1:45–3:45)

### Structured output + guardrail (1:45–2:10)
- Concept 1: typed `result.parsed` so *downstream code* can route (not humans reading text).
- Concept 2: a guardrail is a runtime safety net that **raises** on violation.
- The guardrail block is deterministic (the agent surfaces the KB's support email → `no_pii` blocks). Use it to discuss **false positives / tuning** — guardrails are literal.
- ✅ `BLOCKED by no_pii guardrail ✅ → PII detected: email`.

### Local UI (2:10–2:40)
- Run `python seed_ui.py` first (generates 5 varied traces incl. a guardrail block), then `fastaiagent ui` **from the lab4 folder**.
- Drive it on the projector: `/traces` → open a trace → **span tree** (prompt → LLM → tool → answer, with timing/tokens/cost). Then `/agents` → Dependencies, and `/guardrails` → the blocked email.
- Message: *this is your debugging surface for the rest of the day — no more print().*
- Classroom tip: `fastaiagent ui --no-auth` to skip the login.

### Supervisor + Worker team (2:40–3:15)
- Concept: split a bloated single agent into focused workers; a supervisor delegates and merges.
- The demo question needs **both** workers → `['delegate_to_support', 'delegate_to_billing']`.
- Optional 5-min flourish: `build_app(runners=[supervisor])` → show the team topology graph at `/workflows/supervisor/customer-service`.
- Aside: **Supervisor** (delegate down) vs **Swarm** (hand off sideways) — same ergonomics.

### Evaluation (3:15–3:45)
- Concept: "it worked when I tried it" isn't a test. `Dataset` + `scorers` → pass rate; wire into CI.
- Run it (100% green), then **make it fail on purpose** (add a Moon-shipping case, or break the prompt) and re-run so they *feel* the eval catch a regression.
- Show the run in the UI `/evals` with per-case click-through to the trace.

## Wrap + Q&A (3:45–3:55)
- Recap the arc: build → **understand RAG** → ground → guard → observe → scale → prove.
- Tease what a day couldn't fit: **Agent Replay**, **durable/HITL agents**, the **optimize** loop.
- Point them at the numbered `examples/` and the docs.

---

## If you're running behind
- Trim first: the Team topology-graph flourish, the eval "make it fail" detour, and shorten "LocalKB as a tool" (it's a 5-min reveal once they've done RAG from scratch).
- Non-negotiable: **Lab 1**, **RAG from scratch** (the headline concept), the **Local UI**, and **Evaluation**.
- If truly crunched, run **RAG from scratch Act A + Act B as an instructor demo** and let students read the code, rather than filling the TODOs live.

## Common failure modes (and the one-line fix)
| Seen in room | Fix |
|---|---|
| `@tool` AttributeError | add the `()` → `@tool()` |
| `ModuleNotFoundError: chromadb` | `pip install -r requirements.txt` (it's the `[chroma]` extra) |
| Embedding call 401 / slow | needs `OPENAI_API_KEY`; the from-scratch lab embeds ~21 chunks + the query |
| KB answers look stale after editing a `.md` | `rm -rf /tmp/nimbus-kb` and re-run (LocalKB persists) |
| UI shows no traces | run the lab from the *same folder* you launch `fastaiagent ui` in (per-folder `local.db`) |
| 401 / no key | `export OPENAI_API_KEY=...` in the active terminal |
