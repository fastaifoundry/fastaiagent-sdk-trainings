"""Lab 3 · more to try — evaluate the two halves of RAG separately.

RAG fails in two different places, and they need different fixes:

    RETRIEVAL   did the search return the chunk that holds the answer?   → chunking, top_k, embedder
    GENERATION  did the model answer from those chunks, and only them?    → prompt, model, guardrails

This script tests RETRIEVAL with no agent and no prompt in the way: kb.search() only,
scored by the SDK's two retrieval scorers:

    ContextRecall     is the gold fact somewhere in the retrieved chunks?     (did we find it?)
    ContextPrecision  are the relevant chunks ranked first?                  (did we rank it well?)

Run from the repo root:   python labs/lab3_eval/retrieval_eval.py
"""

from __future__ import annotations

from desk import DATA, make_llm

from fastaiagent.eval import evaluate
from fastaiagent.eval.rag import ContextPrecision, ContextRecall
from fastaiagent.kb import LocalKB
from fastaiagent.kb.embedding import FastEmbedEmbedder

# question → the sentence a correct answer needs (the "gold" fact)
GOLD = {
    "How many days do I have to request a refund?": "Customers may request a refund within 30 days of the delivery date.",
    "Are digital products refundable?": "Digital products and gift cards are non-refundable.",
    "Who pays for return shipping on a damaged item?": "Return shipping is free for defective, damaged or wrong items.",
    "Do refunds over $50 need approval?": "Refunds over $50 must be approved by a NimbusCart supervisor before they are issued.",
    "How long does international shipping take?": "International orders take 7–14 business days.",
    "What does ERR-4033 mean?": "ERR-4033 means the card was declined by the issuing bank.",
}


def build_index(chunk_size: int) -> LocalKB:
    kb = LocalKB(
        name=f"retrieval_eval_{chunk_size}",
        chunk_size=chunk_size,
        chunk_overlap=20,
        embedder=FastEmbedEmbedder(),
        persist=False,  # in memory: this index exists only for the experiment
    )
    kb.add(str(DATA / "kb"))
    return kb


if __name__ == "__main__":
    judge = make_llm()
    scorers = [ContextRecall(llm=judge), ContextPrecision(llm=judge)]
    print(f"{'experiment':28s} {'context_recall':>15s} {'context_precision':>18s}")
    for chunk_size in (120, 512):
        kb = build_index(chunk_size)
        for top_k in (1, 3):
            # One dataset row per question; "contexts" = what retrieval returned, in rank order.
            rows = [
                {"input": q, "expected": gold, "contexts": [r.chunk.content for r in kb.search(q, top_k=top_k)]}
                for q, gold in GOLD.items()
            ]
            res = evaluate(lambda q: "", rows, scorers=scorers, concurrency=len(rows), persist=False)
            m = {name: sum(r.score for r in rs) / len(rs) for name, rs in res.scores.items()}
            label = f"chunk_size={chunk_size} top_k={top_k}"
            print(f"{label:28s} {m['context_recall']:15.2f} {m['context_precision']:18.2f}")
    print(
        "\nRead it like an engineer:\n"
        "  · recall low at top_k=1 but high at top_k=3 → the right chunk is found, just not first: keep\n"
        "    top_k ≥ 3 (kb.as_tool() searches top_k=5 by default, so the Refund Desk is covered).\n"
        "  · recall low everywhere → fix chunking or the embedder; no prompt change will help.\n"
        "  · precision drops as top_k grows → more noise reaches the model: a reason not to max out top_k.\n"
        "  · run it twice: the numbers wobble a little (the scorers use an LLM judge). See repeat_runs.py."
    )
