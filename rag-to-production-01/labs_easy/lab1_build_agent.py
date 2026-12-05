"""Easy Lab 1 · Build an agent.

An agent = a model + instructions + tools. This one answers policy questions from a
knowledge base and quotes refunds with a Python function.

Run from the repo root:   python labs_easy/lab1_build_agent.py
"""

from fastaiagent import Agent, LLMClient, tool
from fastaiagent.kb import LocalKB
from fastaiagent.kb.embedding import FastEmbedEmbedder

# 1. The model. The API key is read from OPENAI_API_KEY in your environment, never from code.
llm = LLMClient(provider="openai", model="gpt-5-mini", reasoning="minimal")

# 2. The knowledge base: the policy documents in data/kb, indexed on the first run.
#    Its name is used again in step 4: the search tool will be called search_nimbus_help.
kb = LocalKB(name="nimbus_help", path=".fastaiagent/kb", embedder=FastEmbedEmbedder())
if kb.status()["chunk_count"] == 0:
    kb.add("data/kb")

# 3. A tool: a plain Python function the model can decide to call.
ORDERS = {
    "NC-100001": {"item": "Wireless Mouse", "price": 24.00, "delivered_days_ago": 5},
    "NC-100004": {"item": "4K Monitor", "price": 329.00, "delivered_days_ago": 3},
    "NC-100006": {"item": "Headphones", "price": 149.00, "delivered_days_ago": 45},
}


@tool(name="refund_quote")
def refund_quote(order_id: str, defective: bool) -> str:
    """Quote the refund for an order. Set defective=True when the item arrived broken or wrong."""
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        return f"No order found with ID {order_id}."
    if order["delivered_days_ago"] > 30:
        return f"NOT ELIGIBLE: delivered {order['delivered_days_ago']} days ago; the window is 30 days."
    fee = 0.00 if defective else 5.00  # money is computed by code, never by the model
    return f"QUOTE: ${order['price'] - fee:.2f} for {order_id} ({order['item']}), return fee ${fee:.2f}."


# 4. The agent: the model, its instructions and its tools.
desk = Agent(
    name="easy-desk",
    system_prompt=(
        "You are the NimbusCart Refund Desk. Answer in one or two sentences. "
        "For policy questions, always search the knowledge base first. "
        "For refund amounts, always use refund_quote; never calculate money yourself."
    ),
    llm=llm,
    # Two tools. kb.as_tool() turns the knowledge base into a search tool. The SDK names it
    # search_<name of the knowledge base>: here search_nimbus_help, as you see in the output.
    tools=[kb.as_tool(), refund_quote],
)

if __name__ == "__main__":
    for question in [
        "How many days do I have to request a refund?",
        "My mouse NC-100001 arrived broken. How much would I get back?",
        "Can I still return my headphones, order NC-100006?",
    ]:
        result = desk.run(question)
        print(f"\nQ: {question}")
        print(f"A: {result.output}")
        print(f"   tools: {[call['tool_name'] for call in result.tool_calls]}   trace: {result.trace_id}")
