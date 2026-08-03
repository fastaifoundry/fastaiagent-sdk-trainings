"""Lab 2 — Ground the agent in a knowledge base (RAG).

The agent from Lab 1 could look up orders but made up policy answers.
Here we give it a searchable knowledge base built from the markdown files
in ../../data/kb/, exposed to the agent as a `search` tool.

Run:  python solution.py
"""

from pathlib import Path

from fastaiagent import Agent, LLMClient, tool
from fastaiagent.kb import LocalKB

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "kb"

# A persistent local KB (hybrid FAISS + BM25 search), stored in one SQLite file.
kb = LocalKB(name="nimbus-help", path="/tmp/nimbus-kb")
if kb.status()["chunk_count"] == 0:  # only ingest once — it's persisted
    for md in sorted(KB_DIR.glob("*.md")):
        kb.add(md.read_text())
    print(f"Ingested KB: {kb.status()}")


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


support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's customer-support assistant. Be concise and friendly.\n"
        "- Use the knowledge-base search tool to find policy facts (refunds, shipping, errors, "
        "membership) before answering. Only state what the search results support.\n"
        "- Use `order_status` for questions about a specific order.\n"
        "- If the knowledge base doesn't cover it, say you're not sure and offer to escalate."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status, kb.as_tool()],  # <-- the KB is just another tool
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
