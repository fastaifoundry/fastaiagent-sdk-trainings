"""Lab 2 — Ground the agent in a knowledge base (RAG).

Fill in the TODOs, then run:  python starter.py
"""

from pathlib import Path

from fastaiagent import Agent, LLMClient, tool
from fastaiagent.kb import LocalKB

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "kb"

# TODO 1: create a LocalKB and load the markdown files into it.
#   kb = LocalKB(name="nimbus-help", path="/tmp/nimbus-kb")
#   Then, if kb.status()["chunk_count"] == 0, loop over KB_DIR.glob("*.md")
#   and call kb.add(md.read_text()) for each file.
kb = None  # <-- replace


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


# TODO 2: add the KB to the agent's tools as  kb.as_tool()  alongside order_status.
support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's support assistant. Be concise.\n"
        "- Use the knowledge-base search tool for policy questions (refunds, shipping, errors).\n"
        "- Use order_status for a specific order.\n"
        "- If the KB doesn't cover it, say you're not sure."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status],  # <-- TODO 2: also include kb.as_tool()
)


if __name__ == "__main__":
    for q in [
        "How many days do I have to return something?",
        "I hit ERR-4012 at checkout — did my payment go through?",
        "Where is my order NC-100002?",
    ]:
        result = support_agent.run(q)
        print(f"\nQ: {q}\nA: {result.output}")
        print(f"   tools: {[tc['tool_name'] for tc in result.tool_calls]}")
