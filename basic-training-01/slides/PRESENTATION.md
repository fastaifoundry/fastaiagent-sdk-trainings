# Presentation source — "Build Real AI Agents with the FastAIAgent SDK"

## Design notes for slide generation
> **To Claude web:** turn this file into a clean slide deck (PPTX or PDF). Guidance:
> - **Audience:** engineering students with some LLM/API exposure. Tone: practical, energetic, code-forward.
> - **Look:** developer-training deck. Dark-friendly, high contrast. A calm accent color (teal or indigo).
>   Monospace for all code. Generous whitespace. One idea per slide.
> - **Structure:** each `## Slide N — Title` below is one slide. Bullets are on-slide text (keep them terse).
>   `> Speaker note:` lines are presenter notes — put them in the notes area, not on the slide.
> - Render code blocks as real code (syntax-highlighted), not screenshots. Keep them short.
> - ~26 slides. Section-divider slides (Act 1 / Break / Act 2) can be full-bleed color.
> - Footer on content slides: "FastAIAgent SDK · Hands-on Training".

---

## Slide 1 — Build Real AI Agents
- With the **FastAIAgent SDK**
- A 3.5-hour hands-on build
- You'll ship a real support agent, split it into a team, and prove it works — on your laptop
> Speaker note: Set the promise. Everything today is code they run themselves; nothing is a black box.

## Slide 2 — What we'll build
- **NimbusCart** — a fictional store's customer-support agent
- Starts as one agent answering one question
- Grows: tools → knowledge base → guardrails → observability → a team → evaluation
- The theme: **build it → prove it**
> Speaker note: One continuous project. Each lab adds exactly one capability to the same agent.

## Slide 3 — What is an AI agent?
- An **LLM** that can **take actions**, not just chat
- It decides *when* to call your **tools** (functions), reads the results, and responds
- You give it: an identity (**system prompt**), a **model**, and a set of **tools**
- The loop: *think → maybe call a tool → observe → answer*
> Speaker note: Contrast with a plain chatbot. The "decides to call a tool" part is the whole game.

## Slide 4 — The one mental model
```python
from fastaiagent import Agent, LLMClient, tool

agent  = Agent(
    name="my-agent",
    system_prompt="You are helpful.",
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[...],
)
result = agent.run("Hello!")   # call .run() on the agent — there is NO Runner
result.output                  # the text answer
```
- Hold this in your head all day. Everything else is a variation.

## Slide 5 — Three gotchas (say them once, avoid them all day)
- It's **`system_prompt`**, not `instructions`
- There is **no `Runner`** — you call **`.run()`** on the agent directly
- **`@tool()`** always takes parentheses (bare `@tool` errors)
- `result` also gives you `.tool_calls`, `.tokens_used`, `.cost`, `.trace_id`
> Speaker note: Put this slide back up whenever someone hits an error. It's 80% of first-hour bugs.

## Slide 6 — Setup check
- `python -m venv .venv && source .venv/bin/activate`
- `pip install -r requirements.txt`  ← installs `fastaiagent[ui]`
- `export OPENAI_API_KEY=sk-...`
- Smoke test: `python labs/lab1_hello_agent/solution.py`
- ✅ A friendly answer + `Tools: ['order_status']` = you're ready

---

## Slide 7 — Act 1: Build ONE agent
- Labs 1–3 · ~80 minutes
- Hello agent → knowledge base → structured output + guardrail
> Speaker note: Section divider. Full-color slide.

## Slide 8 — Lab 1: your first agent + tool
- A tool is just a Python function with a docstring + type hints
```python
@tool()
def order_status(order_id: str) -> str:
    """Look up a NimbusCart order by its ID."""
    return ORDERS.get(order_id, "not found")

agent = Agent(name="nimbus-support", system_prompt="...use order_status...",
              llm=LLMClient(provider="openai", model="gpt-4o-mini"),
              tools=[order_status])
```
- **You'll see:** the LLM *chooses* to call `order_status` → `Tools: ['order_status']`

## Slide 9 — How the agent uses a tool
- The SDK turns your function's signature + docstring into a **schema** the LLM sees
- The LLM emits a tool call → the SDK runs your function → feeds the result back
- The model then writes the final answer
- **You never call the tool yourself** — the agent decides
> Speaker note: This is the single most important concept. Draw the loop on the whiteboard.

## Slide 10 — Lab 2: ground it in a knowledge base (RAG)
- Problem: in Lab 1 the agent *guessed* policy answers
- Fix: give it your documents to **search** before answering
```python
from fastaiagent.kb import LocalKB
kb = LocalKB(name="nimbus-help", path="/tmp/nimbus-kb")
kb.add(open("refunds.md").read())
agent = Agent(..., tools=[order_status, kb.as_tool()])  # a KB is just a tool
```
- **You'll see:** the refund answer is now grounded in `data/kb/` — **30 days**

## Slide 11 — Why RAG matters
- **Behavior lives in your data, not the model**
- Edit a markdown file → the agent's answer changes. No retraining.
- `LocalKB` = hybrid search (embeddings for meaning + keywords for exact IDs), persisted to SQLite
- The LLM picks the right tool per question: KB for policy, `order_status` for orders

## Slide 12 — Lab 3: structured output
- Return a **typed object**, not a text blob, so code can route it
```python
class SupportReply(BaseModel):
    category: str
    answer: str
    needs_human: bool

agent = Agent(..., output_type=SupportReply)
reply = agent.run("...").parsed      # a real SupportReply, validated
```
- The SDK re-asks the model automatically if the JSON doesn't validate

## Slide 13 — Lab 3: guardrails
- A runtime safety net that inspects inputs/outputs and can **block**
```python
from fastaiagent.guardrail import no_pii, GuardrailPosition
agent = Agent(..., guardrails=[no_pii(position=GuardrailPosition.output)])
# raises GuardrailBlockedError → "PII detected: email"
```
- Built-ins: PII, toxicity, prompt-injection, secrets, groundedness, banned topics
- **Lesson:** guardrails are *literal* — they'll catch even your own support email. You tune them.

---

## Slide 14 — ☕ Break (15 min)
- Next: we look *inside* the agent, then scale it to a team
> Speaker note: Section divider.

## Slide 15 — Act 2: See inside & scale up
- Labs 4–6 · the headline of the day
- Observability → multi-agent teams → evaluation

## Slide 16 — Lab 4: the Local UI
- Every `agent.run()` is **traced** to a local SQLite file
- `fastaiagent ui` → http://127.0.0.1:7842 — no Docker, no signup, nothing leaves your laptop
- See the **span tree**: system prompt → LLM → tool call → answer, with timing, tokens, cost
- Guardrail events, agent dependency graph, and more

## Slide 17 — Stop print()-debugging
- `/traces` — every run, click for the full span tree
- `/agents` — your agent's tools, KB, guardrails as a graph
- `/guardrails` — exactly what was blocked and why
- `/analytics` — token + cost tracking
> Speaker note: Drive this live on the projector. This becomes the debugging surface for Labs 5 & 6.

## Slide 18 — Lab 5: split into a team
- One agent with too many tools gets confused. Split into **focused workers**.
```
Supervisor("customer-service")
   ├── Worker "support"  → order_status + knowledge base
   └── Worker "billing"  → refund_quote
```
```python
supervisor = Supervisor(name="customer-service", llm=llm,
                        workers=[support_worker, billing_worker])
supervisor.run("My order NC-100001 arrived damaged — policy + refund?")
```

## Slide 19 — How delegation works
- The **Supervisor** is itself an LLM; it reads the request and calls `delegate_to_<role>` tools
- Each **Worker** is a normal `Agent` with its own prompt + tools
- The supervisor **merges** the workers' results into one answer
- **You'll see:** `['delegate_to_support', 'delegate_to_billing']` — both workers used
> Speaker note: Optionally show the topology graph at /workflows/supervisor/... via build_app(runners=[...]).

## Slide 20 — Supervisor vs Swarm
- **Supervisor** — a manager delegates *down* to workers, then synthesizes
- **Swarm** — equal peers hand off *sideways* to each other
- Same one-import, one-`.run()` ergonomics — pick the shape that matches your problem
- Chains add deterministic, checkpointed workflows on top

## Slide 21 — Lab 6: prove it works (evaluation)
- "It worked when I tried it" is **not** a test
```python
from fastaiagent.eval import evaluate, Dataset
from fastaiagent.eval.builtins import Contains

ds = Dataset.from_jsonl("data/eval_cases.jsonl")
results = evaluate(agent_fn=answer, dataset=ds, scorers=[Contains(), gave_answer])
print(results.summary())   # pass_rate=100% (6 cases)
```

## Slide 22 — Scorers & CI
- **Scorers** grade each answer: `Contains()`, your own `@Scorer.code`, or LLM-judge / G-Eval
- Runs land in the Local UI `/evals` with per-case click-through to the trace
- Put `evaluate(...)` in CI → a prompt change that regresses **fails the build**
- **Try it:** add a question the KB can't answer → watch the pass rate drop. That's the eval earning its keep.

## Slide 23 — The full loop you just built
- **Build** an agent → **ground** it in data → **guard** it → **observe** it → **scale** it to a team → **prove** it with evals
- Every step ran locally, in code you own
> Speaker note: This is the payoff slide. Recap the arc; let it land.

## Slide 24 — What a day couldn't fit
- **Agent Replay** — fork a failing production trace, fix it, rerun, save as a regression test
- **Durable agents** — pause for human approval for *days*, survive a crash, resume
- **Optimize** — automatically improve your prompt against your eval set
- **20+ model providers**, multimodal (images/PDFs), MCP, framework integrations

## Slide 25 — Keep going
- Explore the numbered `examples/` (01 → 92) — one feature each
- Docs: agents, tools, tracing, evaluation, guardrails, durability
- Rebuild today's agent for *your* domain — swap the KB docs and tools
- The mental model doesn't change: `Agent = LLM + system_prompt + tools`; `agent.run(...)`

## Slide 26 — Thank you / Q&A
- You built a real, observable, tested AI agent today
- Questions?
> Speaker note: Leave contact / repo link here.
