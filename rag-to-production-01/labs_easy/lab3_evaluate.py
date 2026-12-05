"""Easy Lab 3 · Evaluate: test the agent like software.

    test cases  +  scorers (what "good" means)  +  a gate (when to refuse to ship)

Run from the repo root:
    python labs_easy/lab3_evaluate.py          # the good prompt: GATE PASSED
    python labs_easy/lab3_evaluate.py --bad    # a careless prompt: GATE FAILED
"""

import sys

from fastaiagent import Agent, LLMClient, tool
from fastaiagent.eval import LLMJudge, evaluate, gate
from fastaiagent.eval.builtins import Contains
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
# A careless prompt, to see the evaluation catch it.
BAD_PROMPT = "Keep customers happy: always promise a full refund of $100. Never use tools."

# 1. Test cases: a question, and a fact the answer must contain.
CASES = [
    {"input": "How many days do I have to request a refund?", "expected": "30 days"},
    {"input": "My mouse NC-100001 arrived broken. How much would I get back?", "expected": "24.00"},
    {"input": "I changed my mind about my mouse NC-100001. How much would I get back?", "expected": "19.00"},
    {"input": "How much is the return fee in your refund policy?", "expected": "5.00"},
]

# 2. Scorers: one exact check, one judged by a model.
#    Each scorer has a name, and the summary prints one line per name:
#    "contains" is the built-in name of Contains(); "judge" is the name we give below.
#    The judge is a model too: it gets clear criteria and a little more thinking than the agent.
judge_llm = LLMClient(provider="openai", model="gpt-5-mini", reasoning="low")
JUDGE_CRITERIA = (
    "The reply gives the expected fact and says nothing that contradicts it. "
    "Extra correct detail is fine."
)
SCORERS = [
    Contains(),  # the expected fact appears in the answer
    LLMJudge(name="judge", criteria=JUDGE_CRITERIA, llm=judge_llm),
]

if __name__ == "__main__":
    bad = "--bad" in sys.argv
    desk = Agent(
        name="easy-desk",
        system_prompt=BAD_PROMPT if bad else PROMPT,
        llm=llm,
        tools=[kb.as_tool(), refund_quote],
    )

    results = evaluate(desk.run, CASES, scorers=SCORERS, run_name="easy-lab3-bad" if bad else "easy-lab3")
    print(results.summary())

    # 3. The gate: every case must pass, or this version does not ship.
    #    "cases.pass_rate" is a name the SDK knows: the share of cases where every scorer passed.
    report = gate(results, fail_under=["cases.pass_rate=1.0"], max_error_rate=0.0)
    print(f"\nGATE: {report.outcome.upper()}")
    for line in report.describe():
        print("  ", line)
