# Lab 2 — Ground the agent in a knowledge base (RAG)  ⏱️ 25 min

**Goal:** stop the agent from *guessing* policy answers. Give it a searchable
knowledge base built from real documents, exposed as just another tool.

## Why this matters
In Lab 1 the agent could look up an order, but if you asked "what's your refund
window?" it would answer from the LLM's memory — possibly wrong. RAG
(**R**etrieval **A**ugmented **G**eneration) fixes that: search your documents
first, answer only from what you find.

The key line is the punchline of the whole SDK's tool model:
```python
tools=[order_status, kb.as_tool()]   # a knowledge base is just a tool
```

## Steps
1. Open `starter.py`.
2. **TODO 1** — create the `LocalKB` and ingest every `*.md` file from `data/kb/`
   (`kb.add(md.read_text())`). `LocalKB` does **hybrid search** (FAISS embeddings + BM25
   keyword) and persists to a SQLite file, so it only needs ingesting once.
3. **TODO 2** — add `kb.as_tool()` to the agent's `tools=[...]`.
4. Run: `python starter.py`

## ✅ You should see
- `Ingested KB: {... 'chunk_count': 6 ...}` on the first run only.
- The refund answer now says **30 days** and the ERR-4012 answer explains the timeout —
  both grounded in `data/kb/`, with `tools:` showing a `search_*` call.
- The order question still uses `order_status`. The LLM **picks the right tool per question.**

## Try it
- Edit a fact in `data/kb/refunds.md`, delete `/tmp/nimbus-kb`, re-run — the answer changes.
  That's the point: **behavior lives in your data, not the model.**
- Ask something the KB has no answer for ("do you sell laptops?") — a well-behaved agent says it's unsure.
