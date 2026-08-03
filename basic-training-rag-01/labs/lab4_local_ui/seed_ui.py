"""Lab 4 — Generate a variety of traces, then explore them in the Local UI.

This runs the support agent (same one you built in Lab 3) on a handful of
different questions so the Local UI has something interesting to show:
a plain answer, a tool call, a KB search, and a guardrail block.

Run this FIRST:      python seed_ui.py
Then in this folder: fastaiagent ui
Open:                http://127.0.0.1:7842
"""

from pathlib import Path

from pydantic import BaseModel

from fastaiagent import Agent, LLMClient, tool
from fastaiagent._internal.errors import GuardrailBlockedError
from fastaiagent.guardrail import GuardrailPosition, no_pii
from fastaiagent.kb import LocalKB

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "kb"

kb = LocalKB(name="nimbus-help", path="/tmp/nimbus-kb")
if kb.status()["chunk_count"] == 0:
    for md in sorted(KB_DIR.glob("*.md")):
        kb.add(md.read_text())


ORDERS = {
    "NC-100001": {"status": "shipped", "item": "Wireless Mouse", "eta": "2 days"},
    "NC-100002": {"status": "processing", "item": "Mechanical Keyboard", "eta": "4 days"},
    "NC-100003": {"status": "delivered", "item": "USB-C Hub", "eta": "delivered"},
}


@tool()
def order_status(order_id: str) -> str:
    """Look up a NimbusCart order by its ID, e.g. 'NC-100001'."""
    rec = ORDERS.get(order_id.strip().upper())
    if not rec:
        return f"No order found with ID {order_id}."
    return f"Order {order_id}: {rec['item']} — {rec['status']} (ETA {rec['eta']})."


class SupportReply(BaseModel):
    category: str
    answer: str
    needs_human: bool


support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's support assistant. Use the knowledge-base search tool for "
        "policy questions and order_status for orders. Classify each request and decide "
        "whether it needs a human."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status, kb.as_tool()],
    output_type=SupportReply,
    guardrails=[no_pii(position=GuardrailPosition.output)],
)


QUESTIONS = [
    "What's your refund policy for digital goods?",           # KB search
    "Where is my order NC-100001?",                            # tool call
    "How long does international shipping take?",               # KB search
    "My order NC-999999 never arrived.",                       # tool → not found
    "What email do I use to reach support?",                   # guardrail block (email)
]

if __name__ == "__main__":
    for q in QUESTIONS:
        try:
            r = support_agent.run(q)
            print(f"✓ {q}\n    → [{r.parsed.category}] {r.parsed.answer[:70]}...  (trace {r.trace_id})")
        except GuardrailBlockedError as e:
            print(f"⛔ {q}\n    → blocked: {e}")

    print("\nNow run:  fastaiagent ui   (from this folder) and open http://127.0.0.1:7842")
