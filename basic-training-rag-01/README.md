# Build Real AI Agents with the FastAIAgent SDK
### A ~4-hour hands-on training

Build **one** customer-support agent for a fictional store (**NimbusCart**), grow it
capability by capability, then split it into a multi-agent team and **prove it works**
with evaluations — all on your laptop, nothing in the cloud.

> **Audience:** engineers with some LLM/API exposure.
> **You need:** Python 3.10+, an IDE, and your own OpenAI API key. See [SETUP.md](SETUP.md).

---

## The arc — "build it → prove it"

Follow the **Step** order below. (Folder names carry their original numbers — the
RAG-from-scratch deep-dive was inserted between Lab 1 and Lab 2, so `folder ≠ step`; the
paths are linked so you never lose your place.)

| Step | Lab | You learn | Folder | Time |
|---|-----|-----------|--------|------|
| 1 | Hello agent + first tool | `Agent`, `LLMClient`, `system_prompt`, `@tool()` | [lab1_hello_agent](labs/lab1_hello_agent/) | 25 min |
| 2 | **RAG from scratch → LocalKB** ⭐ | the 4 RAG stages by hand (ChromaDB + embeddings), then the shortcut | [lab1b_rag_from_scratch](labs/lab1b_rag_from_scratch/) | 35 min |
| 3 | LocalKB as an agent tool | `kb.as_tool()` — the agent does RAG on its own | [lab2_rag_kb](labs/lab2_rag_kb/) | 20 min |
| 4 | Structured output + a guardrail | `output_type=`, `no_pii` guardrail | [lab3_structured_guardrail](labs/lab3_structured_guardrail/) | 25 min |
| — | ☕ **Break** | | | 15 min |
| 5 | See inside it: the Local UI | tracing, span tree, cost, guardrail events | [lab4_local_ui](labs/lab4_local_ui/) | 30 min |
| 6 | Split into a team | `Supervisor` + `Worker`, delegation, topology | [lab5_team](labs/lab5_team/) | 35 min |
| 7 | Prove it works: evaluation | `Dataset`, `evaluate()`, scorers, `/evals` | [lab6_eval](labs/lab6_eval/) | 30 min |
| — | Wrap + Q&A | Replay, durability/HITL, optimize | | 10 min |

⭐ = the RAG deep-dive added on request; it opens the box that `LocalKB` hides.

Each lab folder has three files:
- **`README.md`** — the lab, in ~5 steps, with a ✅ checkpoint.
- **`starter.py`** — the scaffold you fill in (look for `TODO:`).
- **`solution.py`** — the finished version to check against.

(The RAG lab adds a fourth file, `evaluate_rag.py` — an optional coda that scores your RAG
with faithfulness / relevancy / context-precision / recall. The Local UI lab has `seed_ui.py`
instead of a starter/solution pair.)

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
