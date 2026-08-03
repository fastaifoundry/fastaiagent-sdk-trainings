"""Lab 3 — Make the agent production-shaped: structured output + a guardrail.

Two upgrades a real support agent needs:
  1. Structured output  — return a typed object (category / answer / needs_human),
     not just a blob of text, so downstream code can route it.
  2. A guardrail         — block personal data (PII) from leaking into a reply.

Run:  python solution.py
"""

from pathlib import Path

from pydantic import BaseModel

from fastaiagent import Agent, LLMClient, tool
from fastaiagent._internal.errors import GuardrailBlockedError  # raised when a guardrail blocks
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


# 1) The typed shape we want back from every turn.
class SupportReply(BaseModel):
    category: str        # e.g. "refund", "shipping", "order", "account", "other"
    answer: str          # the customer-facing reply
    needs_human: bool    # should this be escalated to a human agent?


support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's support assistant. Use the knowledge-base search tool for "
        "policy questions and order_status for orders. Classify each request and decide "
        "whether it needs a human. Never repeat a customer's personal data (emails, card "
        "numbers, phone numbers) back to them."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status, kb.as_tool()],
    output_type=SupportReply,                       # <-- typed output
    guardrails=[no_pii(position=GuardrailPosition.output)],  # <-- block PII in the reply
)


if __name__ == "__main__":
    # Normal question → typed object we can route on.
    r = support_agent.run("What's your refund window, and does it cover digital goods?")
    reply: SupportReply = r.parsed
    print("category    :", reply.category)
    print("needs_human :", reply.needs_human)
    print("answer      :", reply.answer)

    # The knowledge base contains a support email address. When the agent tries to
    # surface it, the no_pii guardrail catches the email in the output and blocks the
    # reply — a deterministic way to SEE a guardrail fire. (Real lesson: guardrails are
    # literal; you tune what counts as PII for your use case.)
    print("\n--- guardrail test ---")
    try:
        r2 = support_agent.run("What email address do I use to contact your support team?")
        print("No block — reply:", r2.parsed.answer)
    except GuardrailBlockedError as e:
        print(f"BLOCKED by no_pii guardrail ✅  → {e}")
