# Lab 4 — See inside your agent: the Local UI  ⏱️ 30 min

**Goal:** stop `print()`-debugging. Every `agent.run()` you've done was **traced**
to a local SQLite file. The Local UI turns those traces into a visual span tree —
no Docker, no signup, nothing leaves your laptop.

## Steps
1. In this folder, seed some interesting traces:
   ```bash
   python seed_ui.py
   ```
   This runs the support agent on 5 questions — a KB search, a tool call, a
   not-found order, and one that **trips the PII guardrail**.
2. Start the UI **from this same folder** (so it reads this folder's `.fastaiagent/local.db`):
   ```bash
   fastaiagent ui
   ```
   First run asks you to set a username/password (stored locally, bcrypt-hashed).
   Then open **http://127.0.0.1:7842**.

> Tip: add `--no-auth` in a classroom to skip the login: `fastaiagent ui --no-auth`

## Explore (this is the lab)
- **`/traces`** — your 5 runs. Click one → the **span tree**: system prompt → LLM call →
  tool call → final answer, each with timing, tokens, and cost.
- Find the **`order_status`** call on the NC-100001 trace. See the exact arguments the LLM
  chose and what the tool returned.
- **`/agents`** → `nimbus-support` → its stats and the **Dependencies** tab (tools + KB + guardrails).
- **`/guardrails`** — the **blocked** email reply is here. Click it: what triggered it, which
  rule matched, what happened next.
- **`/analytics`** — tokens and **cost** across the runs.

## ✅ You should be able to answer
- Which question was slowest, and why?
- For the NC-100001 question, what arguments did the LLM pass to `order_status`?
- Why was the "contact support" reply blocked?

## Talking point
This is the debugging surface for the rest of the day. When your team agent misbehaves
in Lab 5, or an eval fails in Lab 6, **this is where you look.**
