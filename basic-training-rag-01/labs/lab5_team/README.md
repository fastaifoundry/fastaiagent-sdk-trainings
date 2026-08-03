# Lab 5 — Split one agent into a team (Supervisor + Workers)  ⏱️ 35 min

**Goal:** when one agent's prompt gets bloated and it fumbles tool choices, split it
into **focused workers** coordinated by a **supervisor**. This is the first headline
of the afternoon: real systems are *teams* of agents.

## The shape
```
Supervisor("customer-service")          ← decides who handles what, merges the answer
   ├── Worker "support"  → order_status + knowledge base
   └── Worker "billing"  → refund_quote
```
- A **`Worker`** wraps an ordinary `Agent` with a `role` + `description`.
- The **`Supervisor`** is itself an LLM; it reads the request and calls auto-generated
  `delegate_to_<role>` tools to hand work down, then synthesizes one reply.

## Steps
1. Open `starter.py` — the two worker *agents* and their tools are already written.
2. **TODO 1** — wrap each agent in a `Worker(agent=..., role=..., description=...)`.
3. **TODO 2** — build the `Supervisor(name="customer-service", llm=llm, workers=[...])`.
4. Run: `python starter.py`

## ✅ You should see
- A single, coherent answer covering **both** the return policy (from support) **and**
  the refund amount **$24.00** (from billing).
- `Delegations / tools: ['delegate_to_support', 'delegate_to_billing']` — proof the
  supervisor split the work across both workers.

## See it as a graph (optional, 5 min)
Register the supervisor with the UI to render the team topology:
```python
import uvicorn
from fastaiagent.ui.server import build_app
app = build_app(runners=[supervisor])
uvicorn.run(app, host="127.0.0.1", port=7843)
# open http://127.0.0.1:7843/workflows/supervisor/customer-service
```

## Talking point
**Supervisor** = a manager delegating down and merging results. Its cousin **`Swarm`** =
equal peers handing off sideways. Same one-import, one-`.run()` ergonomics. Pick the
shape that matches your org chart.

## Gotcha worth teaching: delegation can lose context
The `refund_quote` tool waives the $5 fee only when called with `defective=True`. But the
*supervisor* decides what to tell the billing worker — and left to itself it often drops
the word "damaged," so the worker applies the fee and you get **$19 instead of $24**,
inconsistently between runs. The fix isn't more code — it's a **supervisor `system_prompt`**
that tells it to pass the damage/defect context down. That's the real multi-agent lesson:
**each hop is a fresh context; if a worker needs a fact, the supervisor has to forward it.**
