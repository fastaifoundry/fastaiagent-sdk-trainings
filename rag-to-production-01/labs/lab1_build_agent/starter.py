"""Lab 1 — Build the NimbusCart Refund Desk (starter: fill in the 4 TODOs).

An agent = an LLM + a system prompt + tools. This one answers policy questions from a
knowledge base (RAG), looks up orders, and quotes refunds with deterministic money math.
It returns a typed reply your code can route on.

Run from the repo root:   python labs/lab1_build_agent/starter.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from fastaiagent import Agent, AgentConfig, LLMClient, tool
from fastaiagent.kb import LocalKB
from fastaiagent.kb.embedding import FastEmbedEmbedder

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
ORDERS: dict[str, dict] = json.loads((DATA / "orders.json").read_text())

# ── 1. The model ───────────────────────────────────────────────────────────────
# Where is the API key? Not in this file. With no api_key= argument, LLMClient reads
# OPENAI_API_KEY from the environment: the variable you exported in SETUP.md, step 4.
# Each provider reads its own variable (ANTHROPIC_API_KEY, GEMINI_API_KEY, ...).
# To supply a key yourself, e.g. from a secrets manager: LLMClient(..., api_key=...).
#
# gpt-5-mini is a reasoning model. reasoning="minimal" keeps a turn around 5 s.
# Try NIMBUS_REASONING=low (or "") and compare the latency printed below.
REASONING = os.environ.get("NIMBUS_REASONING", "minimal")
llm = LLMClient(
    provider="openai",  # its key: OPENAI_API_KEY, read from the environment
    model=os.environ.get("NIMBUS_MODEL", "gpt-5-mini"),
    **({"reasoning": REASONING} if REASONING else {}),
)


# ── 2. The knowledge base (RAG) ────────────────────────────────────────────────
def load_kb() -> LocalKB:
    """Chunk + embed + index data/kb/ on the first run; reuse the index after that.

    Edited data/kb? Re-index from the repo root:  fastaiagent kb clear --name nimbus_help
    """
    kb = LocalKB(
        name="nimbus_help",
        path=str(ROOT / ".fastaiagent" / "kb"),  # the SDK default location: `fastaiagent kb ...` sees it
        embedder=FastEmbedEmbedder(),  # a local embedding model: no API calls
    )
    if kb.status()["chunk_count"] == 0:
        kb.add(str(DATA / "kb"))  # a whole folder: every .md / .txt / .pdf in it
    return kb


kb = load_kb()


# ── 3. Tools: plain Python functions the LLM can decide to call ────────────────
@tool(name="order_lookup", replay_class="read_only")
def order_lookup(order_id: str) -> str:
    """Look up a NimbusCart order by its ID (format NC-XXXXXX): item, price, delivery status."""
    o = ORDERS.get(order_id.strip().upper())
    if o is None:
        return f"No order found with ID {order_id}."
    delivered = (
        f"delivered {o['delivered_days_ago']} days ago" if o["status"] == "delivered" else o["status"]
    )
    refunded = " Already refunded." if o["refunded"] else ""
    return f"{order_id.upper()}: {o['item']}, paid ${o['price']:.2f}, {delivered}.{refunded}"


# TODO 1: make this function a tool the LLM can call. Decorate it with
#         @tool(name="refund_quote", replay_class="read_only")
#         (the docstring + type hints become the schema the model sees)
def refund_quote(order_id: str, defective: bool) -> str:
    """Quote (do NOT issue) the refund for an order, applying the refund policy.

    Set defective=True when the item arrived damaged, broken, defective or wrong
    (no return fee). Otherwise a $5.00 return fee is deducted.
    """
    o = ORDERS.get(order_id.strip().upper())
    if o is None:
        return f"No order found with ID {order_id}."
    oid = order_id.strip().upper()
    if o["status"] != "delivered":
        return f"NOT ELIGIBLE: {oid} has not been delivered yet (status: {o['status']})."
    if o["refunded"]:
        return f"NOT ELIGIBLE: {oid} has already been refunded."
    if o["type"] in ("digital", "gift_card"):
        return f"NOT ELIGIBLE: {oid} is a {o['type'].replace('_', ' ')}; these are non-refundable."
    if o["delivered_days_ago"] > 30:
        return f"NOT ELIGIBLE: {oid} was delivered {o['delivered_days_ago']} days ago; the window is 30 days."
    # TODO 2: the $5.00 return fee is waived (0.00) when the item is defective.
    fee = ...  # money is computed by code, never by the LLM
    amount = o["price"] - fee
    approval = "yes" if amount > 50 else "no"
    return (
        f"QUOTE (not issued): ${amount:.2f} for {oid} ({o['item']}, paid ${o['price']:.2f}, "
        f"return fee ${fee:.2f}). Supervisor approval required: {approval}."
    )


# ── 4. A typed reply: code can route on it, tests can check it ─────────────────
class DeskReply(BaseModel):
    category: Literal["policy", "order", "refund", "other"]
    answer: str
    refund_status: Literal["none", "quoted", "pending_approval", "issued", "declined", "not_eligible"]
    needs_human: bool


# ── 5. The agent ───────────────────────────────────────────────────────────────
desk = Agent(
    name="refund-desk",
    system_prompt=(
        "You are the NimbusCart Refund Desk. Be concise: at most 3 sentences in `answer`.\n"
        "- Policy questions: search the knowledge base first and only state what it says.\n"
        "- Order questions: use order_lookup.\n"
        "- Refund amounts: ALWAYS use refund_quote; never calculate money yourself. "
        "Use defective=true when the item arrived damaged, broken, defective or wrong.\n"
        "- You can quote refunds but not issue them yet (that arrives in Lab 2).\n"
        "- Set needs_human=true when you cannot resolve the request."
    ),
    llm=llm,
    # TODO 3: give the agent the knowledge base too: kb.as_tool() is just another tool
    tools=[order_lookup, refund_quote],
    # TODO 4: ask for a typed reply instead of free text:  output_type=DeskReply,
    config=AgentConfig(max_iterations=8, timeout_seconds=120),  # run limits: never loop forever
)


if __name__ == "__main__":
    for question in [
        "How many days do I have to request a refund?",
        "My mouse NC-100001 arrived broken. How much would I get back?",
        "Can I return my photo editing software, order NC-100005?",
    ]:
        result = desk.run(question)
        reply: DeskReply | None = result.parsed
        print(f"\nQ: {question}")
        if reply is None:  # structured output failed validation after retries
            print("  (unparsed)", result.output)
            continue
        print(f"  category={reply.category}  refund_status={reply.refund_status}  needs_human={reply.needs_human}")
        print(f"  answer: {reply.answer}")
        print(f"  tools : {[tc['tool_name'] for tc in result.tool_calls]}")
        print(f"  args  : {[tc['arguments'] for tc in result.tool_calls]}")
        print(f"  {result.latency_ms / 1000:.1f}s · {result.tokens_used} tokens · ${result.cost:.4f} · trace {result.trace_id}")
