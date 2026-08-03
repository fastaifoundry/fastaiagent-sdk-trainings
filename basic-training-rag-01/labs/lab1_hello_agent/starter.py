"""Lab 1 — Hello support agent + your first tool.

Fill in each TODO, then run:  python starter.py
(Compare with solution.py only after you've tried it yourself.)
"""

from fastaiagent import Agent, LLMClient, tool

# A tiny fake "orders database". A real agent would call your internal API here.
ORDERS = {
    "NC-100001": {"status": "shipped", "item": "Wireless Mouse", "eta": "2 days"},
    "NC-100002": {"status": "processing", "item": "Mechanical Keyboard", "eta": "4 days"},
    "NC-100003": {"status": "delivered", "item": "USB-C Hub", "eta": "delivered"},
}


# TODO 1: Turn this into a tool the agent can call.
#   Add the  @tool()  decorator directly above the function.
#   (Remember the parentheses — @tool always needs them.)
def order_status(order_id: str) -> str:
    """Look up a NimbusCart order by its ID, e.g. 'NC-100001'."""
    rec = ORDERS.get(order_id.strip().upper())
    if not rec:
        return f"No order found with ID {order_id}."
    return f"Order {order_id}: {rec['item']} — {rec['status']} (ETA {rec['eta']})."


# TODO 2: Build the agent.
#   name="nimbus-support"
#   system_prompt="You are NimbusCart's support assistant. Be concise. Use order_status for orders."
#   llm=LLMClient(provider="openai", model="gpt-4o-mini")
#   tools=[order_status]
support_agent = None  # <-- replace with Agent(...)


if __name__ == "__main__":
    # TODO 3: run the agent and print the answer.
    result = support_agent.run("Hi, where is my order NC-100001?")
    print("Answer :", result.output)
    print("Tools  :", [tc["tool_name"] for tc in result.tool_calls])
    print("Trace  :", result.trace_id)
