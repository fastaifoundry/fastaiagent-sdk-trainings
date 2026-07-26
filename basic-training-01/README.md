# Build Real AI Agents with the FastAIAgent SDK
### A 3.5-hour hands-on training

Build **one** customer-support agent for a fictional store (**NimbusCart**), grow it
capability by capability, then split it into a multi-agent team and **prove it works**
with evaluations — all on your laptop, nothing in the cloud.

> **Audience:** engineers with some LLM/API exposure.
> **You need:** Python 3.10+, an IDE, and your own OpenAI API key. See [SETUP.md](SETUP.md).

---

## The arc — "build it → prove it"

| # | Lab | You learn | Time |
|---|-----|-----------|------|
| 1 | [Hello agent + first tool](labs/lab1_hello_agent/) | `Agent`, `LLMClient`, `system_prompt`, `@tool()` | 25 min |
| 2 | [Ground it in a knowledge base](labs/lab2_rag_kb/) | `LocalKB`, RAG, `kb.as_tool()` | 25 min |
| 3 | [Structured output + a guardrail](labs/lab3_structured_guardrail/) | `output_type=`, `no_pii` guardrail | 25 min |
| — | ☕ **Break** | | 15 min |
| 4 | [See inside it: the Local UI](labs/lab4_local_ui/) | tracing, span tree, cost, guardrail events | 30 min |
| 5 | [Split into a team](labs/lab5_team/) | `Supervisor` + `Worker`, delegation, topology | 35 min |
| 6 | [Prove it works: evaluation](labs/lab6_eval/) | `Dataset`, `evaluate()`, scorers, `/evals` | 30 min |
| — | Wrap + Q&A | Replay, durability/HITL, optimize | 10 min |

Each lab folder has three files:
- **`README.md`** — the lab, in ~5 steps, with a ✅ checkpoint.
- **`starter.py`** — the scaffold you fill in (look for `TODO:`).
- **`solution.py`** — the finished version to check against.

A shared story lives in [`data/`](data/): the knowledge-base articles (`data/kb/*.md`)
and the eval dataset (`data/eval_cases.jsonl`).

---

## The one mental model to hold onto
```python
from fastaiagent import Agent, LLMClient, tool

agent  = Agent(name="...", system_prompt="...", llm=LLMClient(provider="openai", model="gpt-4o-mini"), tools=[...])
result = agent.run("...")            # NOT a separate Runner — call .run() on the agent
result.output       # the text
result.tool_calls   # what tools it chose
result.trace_id     # open this in the Local UI
```
Three gotchas we call out repeatedly: it's **`system_prompt`** (not `instructions`),
there is **no `Runner`**, and **`@tool()`** always takes parentheses.

## How to run any lab
```bash
source .venv/bin/activate
cd labs/lab1_hello_agent
python solution.py        # or edit and run starter.py
```

## What's next (after the session)
The SDK does a lot more than a day can cover — **Agent Replay** (fork a failing trace,
fix, rerun, save as a regression test), **durable agents** that pause for human approval
for days, and an **optimize** loop that improves your prompt against your eval set.
Explore the numbered examples in the parent `examples/` folder.
