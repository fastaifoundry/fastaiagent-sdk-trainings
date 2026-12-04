# Lab 1 — Build the Refund Desk agent  ⏱️ 20 min

**Goal:** build the NimbusCart Refund Desk. It answers policy questions from a knowledge
base (RAG), looks up orders, and **quotes refunds with code, never with the LLM**. Every
turn returns a **typed reply** your application can route on.

```
customer ──► Agent (gpt-5-mini) ──┬── search_nimbus_help   the knowledge base (RAG) is just a tool
                                  ├── order_lookup         read_only
                                  └── refund_quote         read_only, deterministic money math
                     returns ──► DeskReply(category, answer, refund_status, needs_human)
```

## The one mental model
```python
agent  = Agent(name=..., system_prompt=..., llm=LLMClient(...), tools=[...], output_type=...)
result = agent.run("...")     # call .run() on the agent itself; there is no Runner
result.parsed                 # the typed DeskReply (or None if it never validated)
result.tool_calls             # which tools the LLM chose, with their arguments
result.trace_id               # every run is traced; Lab 5 opens it in the Local UI
```

**Where is the API key?** Not in the code. `LLMClient(provider="openai", ...)` reads
`OPENAI_API_KEY` from the environment: the variable you exported in [SETUP.md](../../SETUP.md),
step 4. Each provider reads its own variable (`ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, …). To supply
a key yourself, for example from a secrets manager, pass `LLMClient(..., api_key=...)`.

## Steps
Run everything **from the repo root** (`rag-to-production-01/`).

1. Open `labs/lab1_build_agent/starter.py` and read it top to bottom. It has five numbered sections.
2. **TODO 1:** decorate `refund_quote` with `@tool(name="refund_quote", replay_class="read_only")`.
   `replay_class` declares what the tool does to the world: `read_only`, `idempotent` or
   `side_effecting`. Replay and approvals rely on it.
3. **TODO 2:** fill in the fee rule: `$5.00`, waived (`0.00`) when `defective` is true.
4. **TODO 3:** add `kb.as_tool()` to `tools=[...]`.
5. **TODO 4:** add `output_type=DeskReply` to the agent.
6. Run it: `python labs/lab1_build_agent/starter.py`

## ✅ You should see
- **Q1 (policy):** `category=policy`, the answer says **30 days**, and `tools: ['search_nimbus_help']`.
- **Q2 (broken mouse):** `refund_status=quoted`, **$24.00**, and the args show
  `refund_quote(..., 'defective': True)`, because the LLM chose `defective=True` from "arrived broken".
- **Q3 (software):** `refund_status=not_eligible` (digital goods are non-refundable).
- Each question takes **~3–5 s** and prints its cost and a `trace` id.

A real run of `solution.py` (your wording and timings will differ a little):
```
Q: How many days do I have to request a refund?
  category=policy  refund_status=none  needs_human=False
  answer: You have 30 days from the delivery date to request a refund.
  tools : ['search_nimbus_help']
  3.1s · 1566 tokens · $0.0005 · trace 7de970a71801c8fdde83fac513360cc4

Q: My mouse NC-100001 arrived broken. How much would I get back?
  category=refund  refund_status=quoted  needs_human=False
  answer: Your quoted refund is $24.00 for NC-100001 (Wireless Mouse). No return fee applies for defective items. I can escalate if you want to proceed with issuing the refund.
  tools : ['order_lookup', 'refund_quote']
  args  : [{'order_id': 'NC-100001'}, {'order_id': 'NC-100001', 'defective': True}]
  4.1s · 1739 tokens · $0.0006 · trace 99bfdebb62f64c6adf0c08061c98c5e4

Q: Can I return my photo editing software, order NC-100005?
  category=refund  refund_status=not_eligible  needs_human=False
  answer: That order is a digital download (photo editing software), and NimbusCart policy states digital products are non-refundable, so it is not eligible for a refund.
  tools : ['order_lookup', 'search_nimbus_help', 'refund_quote']
  7.1s · 3363 tokens · $0.0011 · trace ce0c2bd647920a155efc907530d4d230
```

## Try this (Ex 1.3 — the reasoning dial)
gpt-5-mini *thinks* before answering. More thinking means more latency and cost, and sometimes better answers:
```bash
NIMBUS_REASONING=low python labs/lab1_build_agent/solution.py   # compare the seconds per question
NIMBUS_REASONING=""  python labs/lab1_build_agent/solution.py   # provider default
```
(Windows PowerShell: `$env:NIMBUS_REASONING="low"; python labs/lab1_build_agent/solution.py`)

## Talking point
Look at the answers. They *seem* right, but you have checked three questions by eye.
**Is this agent good?** You can't tell from three questions. That's Lab 3.

## Common errors
| You see | Fix |
|---|---|
| `TypeError: tools[1] is a plain function 'refund_quote', not a Tool. Decorate it with @tool …` | TODO 1: a plain function in `tools=` must be decorated with `@tool(...)` |
| `TypeError: unsupported operand type(s) for -: 'float' and 'ellipsis'` (in the tool output) | TODO 2: replace `fee = ...` |
| `(unparsed) {...}` instead of `category=` | TODO 4: add `output_type=DeskReply` |
| `LLMProviderError` / 401 | `OPENAI_API_KEY` isn't set in *this* terminal (see SETUP.md) |

## More to try
- Swap the model in one line: `LLMClient(provider="anthropic", model="claude-haiku-5-5")` or
  `LLMClient(provider="gemini", model="gemini-3.8-flash")` (needs that provider's key). Lab 2 does this properly.
- Ask something the KB doesn't cover ("Do you sell printers?") and check `needs_human`.
- Print `result.messages` to see exactly what the model saw, tool results included.
