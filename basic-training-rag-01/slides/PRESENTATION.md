# Presentation source — "Build Real AI Agents with the FastAIAgent SDK"

## Design notes for slide generation
> **To Claude web:** turn this file into a clean slide deck (PPTX or PDF). Guidance:
> - **Audience:** engineering students with some LLM/API exposure. Tone: practical, energetic, code-forward.
> - **Look:** developer-training deck. Dark-friendly, high contrast. A calm accent color (teal or indigo).
>   Monospace for all code. Generous whitespace. One idea per slide.
> - **Structure:** each `## Slide N — Title` below is one slide. Bullets are on-slide text (keep them terse).
>   `> Speaker note:` lines are presenter notes — put them in the notes area, not on the slide.
> - **RAG section (slides 11–14):** each slide embeds one "RAG from Scratch" infographic from
>   `images/` (see `images/README.md`). Lay these slides out to hold the large image prominently
>   with the bullets beside/below it — the bullets mirror each infographic. If an image file is
>   missing, fall back to the bullet text.
> - Render code blocks as real code (syntax-highlighted), not screenshots. Keep them short.
> - ~32 slides. Section-divider slides (Act 1 / Break / Act 2) can be full-bleed color.
> - Footer on content slides: "FastAIAgent SDK · Hands-on Training".

---

## Slide 1 — Build Real AI Agents
- With the **FastAIAgent SDK**
- A ~4-hour hands-on build
- You'll ship a real support agent, learn how RAG works under the hood, split it into a team, and prove it works — on your laptop
> Speaker note: Set the promise. Everything today is code they run themselves; nothing is a black box.

## Slide 2 — What we'll build
- **NimbusCart** — a fictional store's customer-support agent
- Starts as one agent answering one question
- Grows: tools → **RAG / knowledge base** → guardrails → observability → a team → evaluation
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
- `pip install -r requirements.txt`  ← installs `fastaiagent[ui,chroma]`
- `export OPENAI_API_KEY=sk-...`
- Smoke test: `python labs/lab1_hello_agent/solution.py`
- ✅ A friendly answer + `Tools: ['order_status']` = you're ready

---

## Slide 7 — Act 1: Build & ground ONE agent
- Hello agent → **RAG from scratch** → LocalKB → structured output + guardrail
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
- The model then writes the final answer — **you never call the tool yourself**
- But ask it "what's your refund policy?" and it will *guess*. We fix that next.
> Speaker note: This sets up RAG: the agent needs a way to look up facts, not invent them.

## Slide 10 — The problem: grounding
- LLMs answer from **memory** — confident, and sometimes wrong
- For *your* policies, prices, docs, the model has no idea
- **RAG** = Retrieval-Augmented Generation: *look it up in your documents first, then answer*
- Next four slides: the four stages of RAG, then we build it by hand
> Speaker note: Motivate before mechanism. Everyone has seen an LLM confidently make something up.

## Slide 11 — RAG Part 1: Indexing
![RAG Part 1 — Indexing](images/rag-1-indexing.png)
- *Prepare documents so they can be searched later — done once, up front.*
- **Document → parse → text → chunk → embed → vector database**
- Each **chunk** (a small passage) becomes a **high-dimensional vector** (an embedding)
- **Key idea:** indexing turns knowledge into **searchable vectors**, before any question is asked
> Speaker note: Show the "Part 1: Indexing" infographic. Emphasize this happens ahead of time.

## Slide 12 — RAG Part 2: Retrieval
![RAG Part 2 — Retrieval](images/rag-2-retrieval.png)
- *Find the most relevant chunks for a user's question.*
- **Question → embed it (same model) → similarity search in the vector DB → top-k chunks**
- Uses the **same embedding space**, so question and chunks are comparable
- **Key idea:** retrieval doesn't generate the answer — it **finds the right knowledge first**
> Speaker note: Show the "Part 2: Retrieval" infographic. Stress: same embedder for docs and query.

## Slide 13 — RAG Part 3: Augmentation
![RAG Part 3 — Augmentation](images/rag-3-augmentation.png)
- *Combine the question with the retrieved context.*
- **Retrieved chunks → context block → prompt = question + context**
- The original question stays central; the chunks become supporting evidence
- **Key idea:** augmentation is where retrieval becomes useful — it **gives the model evidence before it writes**
> Speaker note: Show the "Part 3: Augmentation" infographic. This is the part LocalKB hides.

## Slide 14 — RAG Part 4: Generation
![RAG Part 4 — Generation](images/rag-4-generation.png)
- *Use the prompt + context to produce the final answer.*
- **Prompt (question + context) → LLM → grounded response**
- Best answers rely on the **supplied context**, not unsupported guessing
- **Key idea:** generation is the **last** step, not the only one — good RAG depends on strong indexing, retrieval, and augmentation
> Speaker note: Show the "Part 4: Generation" infographic. Recap the four stages as one pipeline.

## Slide 15 — Lab: RAG from scratch (do all four stages by hand)
```python
chunks = chunk_text(doc, chunk_size=200)                    # 1 index: chunk
vecs   = OpenAIEmbedder().embed([c.content for c in chunks])#   index: embed
collection.add(embeddings=vecs, documents=[...])            #   index: store (ChromaDB)
q      = OpenAIEmbedder().embed([question])                 # 2 retrieve: encode query
hits   = collection.query(query_embeddings=q, n_results=3)  #   retrieve: search
prompt = f"Context:\n{hits}\n\nQuestion: {question}"        # 3 augment
answer = llm.complete([UserMessage(prompt)]).content        # 4 generate
```
- Real ChromaDB, real embeddings, all local. **You'll see** ~21 chunks → a grounded answer.

## Slide 16 — The marriage: LocalKB *is* this pipeline
```python
kb = LocalKB(search_type="vector",
             embedder=OpenAIEmbedder(),                                  # same embedder
             vector_store=ChromaVectorStore(collection="nimbus", dimension=1536))  # same Chroma
kb.add(doc)          # stages 1 (chunk + embed + store) — one call
kb.search(question)  # stage 2 — one call
```
- **Same ChromaDB. Same embeddings. ~20 lines → 3.**
- `LocalKB` isn't magic and isn't a different thing — it's the same RAG pipeline, folded up
> Speaker note: This is the payoff of the deep-dive. Say it out loud; it kills the "KB is mysterious" feeling.

## Slide 17 — LocalKB as a tool (the agent does RAG for you)
- Hand the knowledge base to the agent — now even retrieval/augment/generate disappear
```python
agent = Agent(..., tools=[order_status, kb.as_tool()])   # a knowledge base is just a tool
```
- **You'll see:** the refund answer is grounded (**30 days**); order questions still use `order_status`
- The LLM picks the right tool per question. **Behavior lives in your data, not the model.**

## Slide 18 — Structured output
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

## Slide 19 — Guardrails
- A runtime safety net that inspects inputs/outputs and can **block**
```python
from fastaiagent.guardrail import no_pii, GuardrailPosition
agent = Agent(..., guardrails=[no_pii(position=GuardrailPosition.output)])
# raises GuardrailBlockedError → "PII detected: email"
```
- Built-ins: PII, toxicity, prompt-injection, secrets, groundedness, banned topics
- **Lesson:** guardrails are *literal* — they'll catch even your own support email. You tune them.

---

## Slide 20 — ☕ Break (15 min)
- Next: we look *inside* the agent, then scale it to a team
> Speaker note: Section divider.

## Slide 21 — Act 2: See inside & scale up
- Observability → multi-agent teams → evaluation

## Slide 22 — The Local UI
- Every `agent.run()` is **traced** to a local SQLite file
- `fastaiagent ui` → http://127.0.0.1:7842 — no Docker, no signup, nothing leaves your laptop
- See the **span tree**: system prompt → LLM → tool call → answer, with timing, tokens, cost
- Guardrail events, agent dependency graph, and more

## Slide 23 — Stop print()-debugging
- `/traces` — every run, click for the full span tree
- `/agents` — your agent's tools, KB, guardrails as a graph
- `/guardrails` — exactly what was blocked and why
- `/analytics` — token + cost tracking
> Speaker note: Drive this live on the projector. This becomes the debugging surface for the rest of the day.

## Slide 24 — Split into a team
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

## Slide 25 — How delegation works
- The **Supervisor** is itself an LLM; it reads the request and calls `delegate_to_<role>` tools
- Each **Worker** is a normal `Agent` with its own prompt + tools
- The supervisor **merges** the workers' results into one answer
- **You'll see:** `['delegate_to_support', 'delegate_to_billing']` — both workers used
> Speaker note: Optionally show the topology graph at /workflows/supervisor/... via build_app(runners=[...]).

## Slide 26 — Supervisor vs Swarm
- **Supervisor** — a manager delegates *down* to workers, then synthesizes
- **Swarm** — equal peers hand off *sideways* to each other
- Same one-import, one-`.run()` ergonomics — pick the shape that matches your problem
- Chains add deterministic, checkpointed workflows on top

## Slide 27 — Prove it works (evaluation)
- "It worked when I tried it" is **not** a test
```python
from fastaiagent.eval import evaluate, Dataset
from fastaiagent.eval.builtins import Contains

ds = Dataset.from_jsonl("data/eval_cases.jsonl")
results = evaluate(agent_fn=answer, dataset=ds, scorers=[Contains(), gave_answer])
print(results.summary())   # pass_rate=100% (6 cases)
```

## Slide 28 — Scorers & CI
- **Scorers** grade each answer: `Contains()`, your own `@Scorer.code`, or LLM-judge / G-Eval
- **RAG-specific metrics** (from the RAG lab's `evaluate_rag.py`): **Faithfulness** + **AnswerRelevancy** (generation) and **ContextPrecision** + **ContextRecall** (retrieval) — they tell you *which half* of RAG is failing
- Runs land in the Local UI `/evals` with per-case click-through to the trace
- Put `evaluate(...)` in CI → a prompt change that regresses **fails the build**
- **Try it:** add a question the KB can't answer → watch the pass rate drop. That's the eval earning its keep.

## Slide 29 — The full loop you just built
- **Build** an agent → **understand RAG** → **ground** it in data → **guard** it → **observe** it → **scale** it to a team → **prove** it with evals
- Every step ran locally, in code you own
> Speaker note: This is the payoff slide. Recap the arc; let it land.

## Slide 30 — What a day couldn't fit
- **Agent Replay** — fork a failing production trace, fix it, rerun, save as a regression test
- **Durable agents** — pause for human approval for *days*, survive a crash, resume
- **Optimize** — automatically improve your prompt against your eval set
- **20+ model providers**, multimodal (images/PDFs), MCP, framework integrations

## Slide 31 — Keep going
- Explore the numbered `examples/` (01 → 92) — one feature each
- Docs: agents, tools, tracing, evaluation, guardrails, durability
- Rebuild today's agent for *your* domain — swap the KB docs and tools
- The mental model doesn't change: `Agent = LLM + system_prompt + tools`; `agent.run(...)`

## Slide 32 — Thank you / Q&A
- You built a real, observable, tested AI agent today — and you know how RAG works under the hood
- Questions?
> Speaker note: Leave contact / repo link here.
