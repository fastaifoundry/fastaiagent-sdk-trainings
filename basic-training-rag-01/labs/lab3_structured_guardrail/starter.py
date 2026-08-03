"""Lab 3 — Structured output + a guardrail.

Fill in the TODOs, then run:  python starter.py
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


# TODO 1: define the typed reply shape.
#   class SupportReply(BaseModel):
#       category: str
#       answer: str
#       needs_human: bool
class SupportReply(BaseModel):
    pass  # <-- replace with the three fields above


support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's support assistant. Use the knowledge-base search tool for "
        "policy questions and order_status for orders. Classify each request and decide "
        "whether it needs a human."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status, kb.as_tool()],
    # TODO 2: add  output_type=SupportReply
    # TODO 3: add  guardrails=[no_pii(position=GuardrailPosition.output)]
)


if __name__ == "__main__":
    r = support_agent.run("What's your refund window, and does it cover digital goods?")
    print("parsed:", r.parsed)  # should be a SupportReply once TODO 2 is done

    print("\n--- guardrail test ---")
    try:
        r2 = support_agent.run("What email address do I use to contact your support team?")
        print("No block — reply:", r2.parsed.answer)
    except GuardrailBlockedError as e:
        print(f"BLOCKED by no_pii guardrail ✅  → {e}")
