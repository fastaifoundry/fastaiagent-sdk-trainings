"""Lab 1 — Hello support agent + your first tool.

Run:  export OPENAI_API_KEY=sk-...   &&  python solution.py
"""

from fastaiagent import Agent, LLMClient, tool

# A tiny fake "orders database". A real agent would call your internal API here.
ORDERS = {
    "NC-100001": {"status": "shipped", "item": "Wireless Mouse", "eta": "2 days"},
    "NC-100002": {"status": "processing", "item": "Mechanical Keyboard", "eta": "4 days"},
    "NC-100003": {"status": "delivered", "item": "USB-C Hub", "eta": "delivered"},
}


@tool()  # note the parentheses — @tool always takes () (add name=/description= if you like)
def order_status(order_id: str) -> str:
    """Look up a NimbusCart order by its ID, e.g. 'NC-100001'."""
    rec = ORDERS.get(order_id.strip().upper())
    if not rec:
        return f"No order found with ID {order_id}."
    return f"Order {order_id}: {rec['item']} — {rec['status']} (ETA {rec['eta']})."


# The star of the show: an Agent = LLM + system_prompt + tools.
support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's customer-support assistant. Be concise and friendly. "
        "When a customer asks about an order, call the order_status tool."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status],
)


if __name__ == "__main__":
    result = support_agent.run("Hi, where is my order NC-100001?")
    print("Answer :", result.output)
    print("Tools  :", [tc["tool_name"] for tc in result.tool_calls])
    print("Tokens :", result.tokens_used)
    print("Trace  :", result.trace_id)  # remember this — we open it in the Local UI in Lab 4
