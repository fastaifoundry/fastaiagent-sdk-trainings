# RAG from scratch → the LocalKB shortcut  ⏱️ 35 min

**Goal:** understand what "grounding an agent in your documents" *actually does*.
You'll build **R**etrieval-**A**ugmented **G**eneration by hand with real ChromaDB and
real embeddings — seeing all four stages — then watch `LocalKB` fold them into 3 lines.

> **Core lab. It sits between Lab 1 and Lab 2** — the "open the box" moment right before
> we start *using* `LocalKB`.

## The four stages of RAG
```
1. INDEX     parse → chunk → embed → store in a vector DB     (done once, up front)
2. RETRIEVE  embed the question → similarity search → top chunks
3. AUGMENT   prompt = question + retrieved context
4. GENERATE  send prompt to the LLM → answer grounded in your docs
```
Indexing happens *before* anyone asks a question — it turns knowledge into searchable
vectors. Retrieval *finds* the right knowledge; it doesn't write the answer. Augmentation
is where retrieval becomes useful — it gives the model evidence. Generation is the *last*
step, not the only step.

## Steps
1. Open `starter.py`. **ACT A** has 6 TODOs — one per stage boundary.
2. **TODO 1–3 (Index):** chunk each `data/kb/*.md`, embed the chunks with `OpenAIEmbedder`,
   and `collection.add(...)` them to a raw `chromadb` collection.
3. **TODO 4 (Retrieve):** embed the `QUESTION` and `collection.query(...)` for the top 3.
4. **TODO 5–6 (Augment + Generate):** build `prompt = context + question`, send it with
   `llm.complete([UserMessage(prompt)]).content`.
5. Run: `python starter.py`. **ACT B is already written** — read it.

## ✅ You should see
- Act A prints ~21 chunks → 1536-dim vectors → 3 retrieved chunks → a grounded answer
  (**30 days**, digital goods **non-refundable**).
- Act B prints the **same answer** — but the whole index+retrieve is now:
  ```python
  kb = LocalKB(search_type="vector", embedder=OpenAIEmbedder(),
               vector_store=ChromaVectorStore(collection="nimbus_localkb", dimension=1536))
  kb.add(doc); kb.search(question)
  ```

## The punchline
`LocalKB` **is** this exact pipeline — the *same* ChromaDB engine, the *same* embedding
model, the *same* chunking knobs (`chunk_size` / `chunk_overlap` are `LocalKB` constructor
args, so you keep full control no matter which vector store you plug in) — with the boring
parts folded away. It isn't magic and it isn't a different thing;
it's a higher-altitude view of what you just built. In the **next lab (Lab 2, LocalKB as an
agent tool)** even retrieval + augmentation + generation disappear: you hand the agent
`kb.as_tool()` and it does RAG on its own.

## Try it
- Change `chunk_size=200` to `800` and re-run — fewer, bigger chunks. Watch retrieval change.
- Ask a question the docs don't cover — the grounded prompt makes the model say "not sure"
  instead of hallucinating. That's the whole point of RAG.

## Coda — is your RAG any *good*? (optional, ~10 min)
A grounded answer isn't automatically a good one. Run:
```bash
python evaluate_rag.py
```
It scores the same RAG with four LLM-judged metrics, split by pipeline half:
- **Retrieval** — `ContextPrecision` (are relevant chunks ranked above noise?) and
  `ContextRecall` (do the chunks cover the answer?).
- **Generation** — `Faithfulness` (is the answer grounded, no hallucination?) and
  `AnswerRelevancy` (does it address the question?).

Each prints a score **and a reason**. This is how you tell *which half* of a RAG system is
failing — bad retrieval vs. bad generation need very different fixes. Break it on purpose
(`top_k=1`, or drop an irrelevant doc into `data/kb/`) and watch the right metric fall.

> **Note:** these are *live LLM judges on a live generation*, so `faithfulness` /
> `answer_relevancy` can wobble a bit run-to-run (e.g. 1.00 one run, 0.67 the next if the
> model slips in a claim the context only partly supports). The retrieval metrics
> (`context_precision` / `context_recall`) are stable. That variance is itself the lesson:
> eval scores are measurements, not binary pass/fail — you watch trends, not single runs.
