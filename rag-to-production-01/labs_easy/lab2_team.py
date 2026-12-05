"""Easy Lab 2 · A team: one supervisor, two workers.

Each worker is a small agent with one job. The supervisor reads the request, hands each
part to the right worker, and writes one reply.

Run from the repo root:   python labs_easy/lab2_team.py
"""

from fastaiagent import Agent, LLMClient, Supervisor, Worker, tool
from fastaiagent.kb import LocalKB
from fastaiagent.kb.embedding import FastEmbedEmbedder

llm = LLMClient(provider="openai", model="gpt-5-mini", reasoning="minimal")

kb = LocalKB(name="nimbus_help", path=".fastaiagent/kb", embedder=FastEmbedEmbedder())
if kb.status()["chunk_count"] == 0:
    kb.add("data/kb")

ORDERS = {"NC-100001": {"item": "Wireless Mouse", "price": 24.00}}


@tool(name="refund_quote")
def refund_quote(order_id: str, defective: bool) -> str:
    """Quote the refund for an order. Set defective=True when the item arrived broken or wrong."""
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        return f"No order found with ID {order_id}."
    fee = 0.00 if defective else 5.00
    return f"QUOTE: ${order['price'] - fee:.2f} for {order_id} ({order['item']}), return fee ${fee:.2f}."


# Worker 1: knows orders and money. It has the refund tool and nothing else.
refunds = Agent(
    name="refunds",
    system_prompt="Quote refunds with refund_quote. Never calculate money yourself. One sentence.",
    llm=llm,
    tools=[refund_quote],
)

# Worker 2: knows the policy documents. It has the knowledge base and nothing else.
help_center = Agent(
    name="help-center",
    system_prompt="Answer shipping and policy questions from the knowledge base only. One sentence.",
    llm=llm,
    tools=[kb.as_tool()],  # the knowledge base as a tool; the SDK names it search_nimbus_help
)

# The supervisor: it has no tools of its own. Its "tools" are the workers.
# For each worker the SDK makes a tool called delegate_to_<role>: here delegate_to_refunds
# and delegate_to_help_center. Those are the names you see in the "Steps" line of the output.
team = Supervisor(
    name="easy-team",
    llm=llm,
    workers=[
        Worker(agent=refunds, role="refunds", description="Refund quotes for an order."),
        Worker(agent=help_center, role="help_center", description="Shipping and policy questions."),
    ],
    system_prompt=(
        "Hand each part of the request to the right worker, once. Then write ONE reply to the customer, "
        "at most two sentences, using only what the workers told you."
    ),
)

if __name__ == "__main__":
    question = (
        "My mouse NC-100001 arrived broken: how much would I get back? "
        "And how long does standard domestic shipping take for a replacement?"
    )
    result = team.run(question)
    print(f"Customer: {question}\n")
    print(f"Steps: {[call['tool_name'] for call in result.tool_calls]}")
    print(f"Reply: {result.output}")
    print(f"\n{result.latency_ms / 1000:.1f}s · {result.tokens_used} tokens · trace {result.trace_id}")
