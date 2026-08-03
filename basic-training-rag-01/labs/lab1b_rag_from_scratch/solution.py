"""RAG from scratch, then the LocalKB shortcut  (core lab, sits between Lab 1 and Lab 2).

Retrieval-Augmented Generation (RAG) is how you make an LLM answer from YOUR
documents instead of its memory. It has four stages:

    1. INDEX     parse -> chunk -> embed -> store in a vector DB   (done once, up front)
    2. RETRIEVE  embed the question -> search the vector DB -> top chunks
    3. AUGMENT   build a prompt = question + retrieved context
    4. GENERATE  send that prompt to the LLM -> grounded answer

ACT A does all four by hand with real ChromaDB + real embeddings.
ACT B shows that `LocalKB` is that exact pipeline — same Chroma, same embedder —
with the boring parts folded away.

Run:  python solution.py
"""

from pathlib import Path

import chromadb

from fastaiagent import LLMClient
from fastaiagent.kb.chunking import chunk_text
from fastaiagent.kb.embedding import OpenAIEmbedder
from fastaiagent.llm import UserMessage

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "kb"
QUESTION = "How many days do I have to return something, and are digital goods included?"

embedder = OpenAIEmbedder(model="text-embedding-3-small")  # 1536-dim, uses your OpenAI key
llm = LLMClient(provider="openai", model="gpt-4o-mini")


# ==========================================================================
# ACT A — RAG FROM SCRATCH (all four stages visible)
# ==========================================================================
def act_a_from_scratch() -> str:
    print("=" * 68)
    print("ACT A — RAG from scratch (raw ChromaDB + explicit stages)")
    print("=" * 68)

    # --- STAGE 1: INDEX -------------------------------------------------
    # 1a. parse + chunk: split each doc into small overlapping passages.
    chunks = []
    for md in sorted(KB_DIR.glob("*.md")):
        chunks.extend(chunk_text(md.read_text(), chunk_size=200, overlap=30))
    print(f"[1] indexed {len(chunks)} chunks from {len(list(KB_DIR.glob('*.md')))} documents")

    # 1b. embed: turn each chunk into a vector.
    vectors = embedder.embed([c.content for c in chunks])
    print(f"    embedded -> {len(vectors)} vectors of dim {len(vectors[0])}")

    # 1c. store: put vectors + text into a Chroma collection.
    client = chromadb.Client()  # in-memory; use chromadb.PersistentClient(path=...) to keep it
    collection = client.create_collection("nimbus_scratch")
    collection.add(
        ids=[c.id for c in chunks],
        embeddings=vectors,
        documents=[c.content for c in chunks],
    )
    print(f"    stored in Chroma collection '{collection.name}'")

    # --- STAGE 2: RETRIEVE ---------------------------------------------
    query_vec = embedder.embed([QUESTION])[0]           # encode the query
    hits = collection.query(query_embeddings=[query_vec], n_results=3)
    retrieved = hits["documents"][0]
    print(f"\n[2] retrieved top {len(retrieved)} chunks for the question")
    for i, doc in enumerate(retrieved, 1):
        print(f"    ({i}) {doc[:70]}...")

    # --- STAGE 3: AUGMENT ----------------------------------------------
    context = "\n".join(f"- {d}" for d in retrieved)
    prompt = (
        "Answer the customer using ONLY the context below. If it's not in the "
        f"context, say you're not sure.\n\nContext:\n{context}\n\nQuestion: {QUESTION}"
    )
    print("\n[3] built an augmented prompt (question + retrieved context)")

    # --- STAGE 4: GENERATE ---------------------------------------------
    answer = llm.complete([UserMessage(prompt)]).content
    print("\n[4] generated a grounded answer:\n   ", answer)
    return answer


# ==========================================================================
# ACT B — THE SAME PIPELINE via LocalKB (same Chroma, same embedder)
# ==========================================================================
def act_b_localkb() -> str:
    print("\n" + "=" * 68)
    print("ACT B — the marriage: LocalKB over the SAME Chroma + embedder")
    print("=" * 68)

    from fastaiagent.kb import LocalKB
    from fastaiagent.kb.backends.chroma import ChromaVectorStore

    # Same embedding model, same vector store engine, SAME chunking knobs — LocalKB
    # just wires them. chunk_size/chunk_overlap live on LocalKB and run before the
    # vector store, so you keep full control no matter which backend you plug in.
    kb = LocalKB(
        name="nimbus-chroma",
        search_type="vector",
        chunk_size=200,        # matches Act A's chunk_text(..., chunk_size=200)
        chunk_overlap=30,      # matches Act A's overlap=30
        embedder=OpenAIEmbedder(model="text-embedding-3-small"),
        vector_store=ChromaVectorStore(collection="nimbus_localkb", dimension=1536),
        persist=False,
    )
    for md in sorted(KB_DIR.glob("*.md")):
        kb.add(md.read_text())                       # STAGE 1 (chunk+embed+store) in one call
    hits = kb.search(QUESTION, top_k=3)              # STAGE 2 in one call
    context = "\n".join(f"- {h.chunk.content}" for h in hits)
    prompt = (
        "Answer the customer using ONLY the context below.\n\n"
        f"Context:\n{context}\n\nQuestion: {QUESTION}"
    )
    answer = llm.complete([UserMessage(prompt)]).content   # STAGES 3 + 4, same as before
    print("Same four stages, ~3 lines of setup. Answer:\n   ", answer)
    print(
        "\n➡ And in the NEXT lab (LocalKB as an agent tool), even stages 2-4 disappear: you "
        "hand the agent `kb.as_tool()` and it retrieves + augments + generates on its own."
    )
    return answer


if __name__ == "__main__":
    act_a_from_scratch()
    act_b_localkb()
