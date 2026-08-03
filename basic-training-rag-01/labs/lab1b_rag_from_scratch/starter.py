"""RAG from scratch, then the LocalKB shortcut  (core lab, sits between Lab 1 and Lab 2).

Fill in the TODOs in ACT A to build the four RAG stages by hand.
ACT B is written for you — it's the "reveal".

Run:  python starter.py
"""

from pathlib import Path

import chromadb

from fastaiagent import LLMClient
from fastaiagent.kb.chunking import chunk_text
from fastaiagent.kb.embedding import OpenAIEmbedder
from fastaiagent.llm import UserMessage

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "kb"
QUESTION = "How many days do I have to return something, and are digital goods included?"

embedder = OpenAIEmbedder(model="text-embedding-3-small")
llm = LLMClient(provider="openai", model="gpt-4o-mini")


def act_a_from_scratch() -> str:
    # --- STAGE 1: INDEX ---
    # TODO 1: chunk every *.md in KB_DIR. chunk_text(text, chunk_size=200, overlap=30) -> list[Chunk]
    chunks = []
    for md in sorted(KB_DIR.glob("*.md")):
        chunks.extend(...)  # <-- chunk_text(md.read_text(), chunk_size=200, overlap=30)

    # TODO 2: embed the chunk texts. embedder.embed(list_of_strings) -> list of vectors
    vectors = ...  # <-- embedder.embed([c.content for c in chunks])

    # TODO 3: store ids + embeddings + documents in a Chroma collection.
    client = chromadb.Client()
    collection = client.create_collection("nimbus_scratch")
    # collection.add(ids=[...], embeddings=vectors, documents=[...])
    ...

    # --- STAGE 2: RETRIEVE ---
    # TODO 4: embed the QUESTION and query the collection for the top 3 chunks.
    query_vec = ...  # <-- embedder.embed([QUESTION])[0]
    hits = ...       # <-- collection.query(query_embeddings=[query_vec], n_results=3)
    retrieved = hits["documents"][0]

    # --- STAGE 3: AUGMENT ---
    # TODO 5: build a prompt that includes the retrieved context + the QUESTION.
    context = "\n".join(f"- {d}" for d in retrieved)
    prompt = ...  # <-- f"Answer using ONLY this context:\n{context}\n\nQuestion: {QUESTION}"

    # --- STAGE 4: GENERATE ---
    # TODO 6: send the prompt to the LLM and return the answer text.
    answer = ...  # <-- llm.complete([UserMessage(prompt)]).content
    print("Answer (from scratch):", answer)
    return answer


def act_b_localkb() -> str:
    """The reveal — LocalKB is the same pipeline over the same Chroma + embedder."""
    from fastaiagent.kb import LocalKB
    from fastaiagent.kb.backends.chroma import ChromaVectorStore

    kb = LocalKB(
        name="nimbus-chroma",
        search_type="vector",
        chunk_size=200,        # same knobs as Act A — LocalKB exposes these too
        chunk_overlap=30,
        embedder=OpenAIEmbedder(model="text-embedding-3-small"),
        vector_store=ChromaVectorStore(collection="nimbus_localkb", dimension=1536),
        persist=False,
    )
    for md in sorted(KB_DIR.glob("*.md")):
        kb.add(md.read_text())
    hits = kb.search(QUESTION, top_k=3)
    context = "\n".join(f"- {h.chunk.content}" for h in hits)
    answer = llm.complete([UserMessage(
        f"Answer using ONLY this context:\n{context}\n\nQuestion: {QUESTION}"
    )]).content
    print("Answer (LocalKB, same Chroma):", answer)
    return answer


if __name__ == "__main__":
    act_a_from_scratch()
    act_b_localkb()
