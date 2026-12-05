# From RAG Agent to Production with the FastAIAgent SDK
### A 2-hour hands-on training · `fastaiagent==1.110.0` · `gpt-5-mini`

Build **one** agent for a fictional store, the **NimbusCart Refund Desk**, then take it
the last mile: **prove it works** with evals, **guard it**, **debug it** from its traces,
and **deploy it** with durable approvals, tracing and an eval gate in CI.

The Refund Desk answers policy questions from a knowledge base (RAG), looks up orders,
quotes refunds with deterministic code, and **issues refunds**. Refunds over $50 pause
for a supervisor. Money is where "it looked fine in the demo" stops being good enough.

> **Audience:** engineers who already build with LLMs.
> **You need:** Python 3.10+, an IDE, an OpenAI API key, and Docker (optional, Lab 6). See [SETUP.md](SETUP.md).

---

## The arc: build it → prove it → ship it

| Step | Lab | You learn | Folder | Time |
|---|---|---|---|---|
| 1 | **Build the Refund Desk** | `Agent`, `LLMClient`, `@tool(replay_class=…)`, `LocalKB.as_tool()`, `output_type=`, `AgentConfig` | [lab1_build_agent](labs/lab1_build_agent/) | 20 min |
| 2 | **Tour of the SDK** (pick 2) | providers & fallbacks, streaming, **human approval** (`interrupt` / `resume`), memory per user, middleware & limits, MCP server, teams, multimodal, the coding-assistant skill | [lab2_sdk_options](labs/lab2_sdk_options/) | 20 min |
| 3 | **Evaluate it** ⭐ | `evaluate()`, scorer layers, a custom scorer, passed / failed / **errored** / skipped, `gate()` | [lab3_eval](labs/lab3_eval/) | 20 min |
| 4 | **Guard it** | `responsible_ai()`, PII masking, a `tool_call` guardrail on money, a safety eval | [lab4_guardrails](labs/lab4_guardrails/) | 20 min |
| 5 | **Debug it from traces** (optional) | the Local UI, **Agent Replay**: fork a bad trace → fix → rerun → save as a regression test | [lab5_traces_replay](labs/lab5_traces_replay/) | 20 min |
| 6 | **Deploy it** | `agent serve` vs. FastAPI, durable approvals (Postgres checkpointer), OpenTelemetry, Docker, the eval gate in CI | [lab6_deploy](labs/lab6_deploy/) | 20 min |
| + | Platform (optional) | connect, publish eval runs and traces | [lab7_platform_optional](labs/lab7_platform_optional/) | after |

**New to agents, or short on time? Start with the easy track:** [`labs_easy/`](labs_easy/) has the same six steps as
six small files, one per lab. Each runs as it is, with nothing to fill in and nothing hidden in another file. It has
its own deck: `slides/fastaiagent-rag-to-production-easy.pptx`.

⭐ Lab 3 is the backbone: the gate you choose there is the gate Lab 6's CI enforces.

**Lab folders:**
- Labs 1, 3 and 4: `README.md` (the exercises, with ✅ checkpoints), `starter.py` (fill in the `TODO:`s) and `solution.py`.
- Labs 2, 5 and 6: runnable examples instead of a starter/solution pair.
- Every lab from Lab 2 on carries the same `desk.py`, the finished Refund Desk, so each lab runs on its own.

The shared story lives in [`data/`](data/):

| Path | What it holds |
|---|---|
| `data/kb/*.md` | the help-centre articles |
| `data/orders.json` | 8 orders, each set up to exercise a different refund rule |
| `data/eval/*.jsonl` | the eval suites |

---

## The one mental model
```python
from fastaiagent import Agent, LLMClient, tool

desk = Agent(
    name="refund-desk",
    system_prompt="You are the NimbusCart Refund Desk...",
    # no key in code: LLMClient reads OPENAI_API_KEY from the environment (SETUP.md, step 4)
    llm=LLMClient(provider="openai", model="gpt-5-mini", reasoning="minimal"),
    tools=[kb.as_tool(), order_lookup, refund_quote, issue_refund],   # the KB is just a tool
    output_type=DeskReply,                                             # a typed reply
)
result = desk.run("Please refund my USB-C hub NC-100003")   # .run() on the agent: there is no Runner
result.parsed        # DeskReply(category="refund", refund_status="issued", ...)
result.tool_calls    # what it did, with arguments
result.trace_id      # open it in the Local UI
```

## How to run any lab
**Always from the repo root**, so every trace and eval lands in the same Local UI project:
```bash
source .venv/bin/activate
python labs/lab1_build_agent/solution.py      # or edit and run starter.py
```
The Local UI runs in a **second terminal**. A new terminal starts without the venv, so activate it there too:
```bash
cd rag-to-production-01                       # the repo root, same as the first terminal
source .venv/bin/activate
fastaiagent ui --no-auth                      # the Local UI on http://127.0.0.1:7842
```
If a `fastaiagent` or `pytest` command behaves oddly, run `which fastaiagent`: it must end in `.venv/bin/fastaiagent`
(see [SETUP.md](SETUP.md), Troubleshooting).

## After the session
- **Every lab README** ends with "More to try".
- **The coding-assistant skill:** `fastaiagent skills install` teaches Claude Code (and others) the SDK's current API (Lab 2i).
- **The SDK docs:** optimisation (`optimize`), simulation (`simulate`), swarms, chains, and more.
