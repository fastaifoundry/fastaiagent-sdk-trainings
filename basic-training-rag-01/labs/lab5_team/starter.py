"""Lab 5 — Split one agent into a team (Supervisor + Workers).

Fill in the TODOs, then run:  python starter.py
"""

from pathlib import Path

from fastaiagent import Agent, LLMClient, Supervisor, Worker, tool
from fastaiagent.kb import LocalKB

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "kb"

kb = LocalKB(name="nimbus-help", path="/tmp/nimbus-kb")
if kb.status()["chunk_count"] == 0:
    for md in sorted(KB_DIR.glob("*.md")):
        kb.add(md.read_text())

ORDERS = {
    "NC-100001": {"status": "shipped", "item": "Wireless Mouse", "eta": "2 days", "price": 24.0},
    "NC-100002": {"status": "processing", "item": "Mechanical Keyboard", "eta": "4 days", "price": 89.0},
    "NC-100003": {"status": "delivered", "item": "USB-C Hub", "eta": "delivered", "price": 39.0},
}

llm = LLMClient(provider="openai", model="gpt-4o-mini")


@tool()
def order_status(order_id: str) -> str:
    """Look up a NimbusCart order by its ID, e.g. 'NC-100001'."""
    rec = ORDERS.get(order_id.strip().upper())
    if not rec:
        return f"No order found with ID {order_id}."
    return f"Order {order_id}: {rec['item']} — {rec['status']} (ETA {rec['eta']}, price ${rec['price']:.2f})."


@tool()
def refund_quote(order_id: str, defective: bool = False) -> str:
    """Quote the refund for an order. Non-defective returns pay a $5 restocking fee."""
    rec = ORDERS.get(order_id.strip().upper())
    if not rec:
        return f"No order found with ID {order_id}."
    fee = 0.0 if defective else 5.0
    return f"Order {order_id}: item ${rec['price']:.2f} − ${fee:.2f} fee = ${rec['price'] - fee:.2f} refund."


# Two focused worker agents:
support_agent = Agent(
    name="support",
    system_prompt="You handle order status and policy questions. Use order_status and the knowledge-base search tool.",
    llm=llm,
    tools=[order_status, kb.as_tool()],
)
billing_agent = Agent(
    name="billing",
    system_prompt=(
        "You handle refunds and billing. Use refund_quote to compute refund amounts. "
        "If the item is described as damaged, defective, broken, or the wrong item, call "
        "refund_quote with defective=True (no restocking fee); otherwise leave it False."
    ),
    llm=llm,
    tools=[refund_quote],
)

# TODO 1: wrap each agent in a Worker(agent=..., role="...", description="...").
support_worker = None   # <-- Worker(agent=support_agent, role="support", description="...")
billing_worker = None   # <-- Worker(agent=billing_agent, role="billing", description="...")

# TODO 2: build the Supervisor. Give it a system_prompt so it passes the "damaged"
#   context down to billing (otherwise the fee is applied inconsistently — see README).
#     supervisor = Supervisor(
#         name="customer-service", llm=llm, workers=[support_worker, billing_worker],
#         system_prompt="Delegate and merge answers. When a refund is involved, tell the "
#                       "billing worker whether the item was damaged/defective/wrong (it "
#                       "waives the restocking fee).",
#     )
supervisor = None       # <-- replace


if __name__ == "__main__":
    q = (
        "My order NC-100001 arrived damaged. What's your return policy, "
        "and how much would I get refunded?"
    )
    result = supervisor.run(q)
    print("Answer:\n", result.output)
    print("\nDelegations / tools:", [tc["tool_name"] for tc in result.tool_calls])
