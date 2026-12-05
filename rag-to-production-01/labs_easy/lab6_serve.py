"""Easy Lab 6 · Serve it: an API, a human approval, and a gate before release.

`agent` is a plain variable in this file, so the SDK's commands can load it:

    fastaiagent agent serve labs_easy/lab6_serve.py:agent --host 127.0.0.1 --port 8001
    fastaiagent eval run --agent labs_easy/lab6_serve.py:agent --dataset labs_easy/smoke.jsonl \\
        --scorers contains --fail-under contains=1.0 --max-error-rate 0

The README has the curl commands to try. Names you will see there that are not in this file:

    /run, /resume, /health    the web addresses `agent serve` creates for any agent
    execution_id              the SDK's id for one run; you pass it to /resume
    no_prompt_injection       the guardrail that responsible_ai() adds on the input (Lab 4)
"""

import fastaiagent as fa
from fastaiagent import Agent, AgentConfig, LLMClient, SQLiteCheckpointer, tool
from fastaiagent.guardrail import responsible_ai
from fastaiagent.kb import LocalKB
from fastaiagent.kb.embedding import FastEmbedEmbedder

# ── Same as Lab 1: the model, the knowledge base, one tool ─────────────────────
llm = LLMClient(provider="openai", model="gpt-5-mini", reasoning="minimal")

kb = LocalKB(name="nimbus_help", path=".fastaiagent/kb", embedder=FastEmbedEmbedder())
if kb.status()["chunk_count"] == 0:
    kb.add("data/kb")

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


PROMPT = (
    "You are the NimbusCart Refund Desk. Answer in one or two sentences. "
    "For policy questions, always search the knowledge base first. "
    "For refund amounts, always use refund_quote; never calculate money yourself."
)

# ── New in this lab ────────────────────────────────────────────────────────────
@tool(name="issue_refund")
def issue_refund(order_id: str, amount: float) -> str:
    """Pay a refund. Call it only after refund_quote, with the quoted amount."""
    if amount > 50:  # a risky action waits for a person; "refund_approval" is a name we choose
        decision = fa.interrupt(
            reason="refund_approval",
            context={"order_id": order_id, "amount": amount},
        )
        if not decision.approved:
            return "DECLINED by the supervisor. Nothing was paid."
    return f"ISSUED: ${amount:.2f} for {order_id}."


agent = Agent(
    name="easy-desk",
    system_prompt=PROMPT + " When asked to refund, call issue_refund with the quoted amount.",
    llm=llm,
    tools=[kb.as_tool(), refund_quote, issue_refund],
    guardrails=responsible_ai(pii=False),  # Lab 4: block prompt injection
    checkpointer=SQLiteCheckpointer(),  # where a paused run waits; it survives a restart
    config=AgentConfig(max_iterations=8, timeout_seconds=60),  # never loop forever
)
