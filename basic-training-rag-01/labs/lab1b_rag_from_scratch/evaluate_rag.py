"""Coda — evaluate your RAG (is it actually grounded?).

Getting an answer is not the same as getting a GOOD, grounded answer. RAG has
its own quality metrics — and they split cleanly into the two halves of the pipeline:

  RETRIEVAL quality (did we fetch the right chunks?)
    - ContextPrecision : are the relevant chunks ranked above the noise?
    - ContextRecall    : do the chunks cover everything the answer needs?

  GENERATION quality (did the model use them well?)
    - Faithfulness     : is the answer grounded in the retrieved context (no hallucination)?
    - AnswerRelevancy  : does the answer actually address the question?

All four are LLM-judged (they need your OpenAI key). Run:  python evaluate_rag.py
"""

from pathlib import Path

from fastaiagent import LLMClient
from fastaiagent.eval.rag import (
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
)
from fastaiagent.kb import LocalKB
from fastaiagent.kb.backends.chroma import ChromaVectorStore
from fastaiagent.kb.embedding import OpenAIEmbedder
from fastaiagent.llm import UserMessage

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "kb"
QUESTION = "How many days do I have to return something, and are digital goods included?"
EXPECTED = "You have 30 days to request a refund; digital products are non-refundable."

llm = LLMClient(provider="openai", model="gpt-4o-mini")

# --- Build the same RAG we just built, then capture what it retrieved + answered ---
kb = LocalKB(
    name="nimbus-eval",
    search_type="vector",
    chunk_size=200,        # same chunking as the lab so we evaluate the same RAG
    chunk_overlap=30,
    embedder=OpenAIEmbedder(model="text-embedding-3-small"),
    vector_store=ChromaVectorStore(collection="nimbus_eval", dimension=1536),
    persist=False,
)
for md in sorted(KB_DIR.glob("*.md")):
    kb.add(md.read_text())

hits = kb.search(QUESTION, top_k=3)
contexts = [h.chunk.content for h in hits]           # the retrieved chunks (ranked)
prompt = "Answer using ONLY this context:\n" + "\n".join(f"- {c}" for c in contexts) + f"\n\nQuestion: {QUESTION}"
answer = llm.complete([UserMessage(prompt)]).content


if __name__ == "__main__":
    print(f"Q: {QUESTION}\nA: {answer}\n")
    print("Retrieval quality")
    p = ContextPrecision().score(input=QUESTION, output=answer, contexts=contexts)
    print(f"  context_precision : {p.score:.2f}  passed={p.passed}  — {p.reason}")
    r = ContextRecall().score(input=QUESTION, output="", expected=EXPECTED, contexts=contexts)
    print(f"  context_recall    : {r.score:.2f}  passed={r.passed}  — {r.reason}")

    print("\nGeneration quality")
    f = Faithfulness().score(input=QUESTION, output=answer, contexts=contexts)
    print(f"  faithfulness      : {f.score:.2f}  passed={f.passed}  — {f.reason}")
    a = AnswerRelevancy().score(input=QUESTION, output=answer, contexts=contexts)
    print(f"  answer_relevancy  : {a.score:.2f}  passed={a.passed}  — {a.reason}")

    print(
        "\nTry breaking it: set top_k=1, or add an irrelevant .md to data/kb/, and re-run —\n"
        "watch context_recall or precision drop. That's how you debug a RAG system."
    )
