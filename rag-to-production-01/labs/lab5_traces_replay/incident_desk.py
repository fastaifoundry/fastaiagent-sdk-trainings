"""Lab 5 — the incident desk: the Refund Desk's order tools, with a SILENT bug.

During a database migration someone added a "temporary" fallback to the order lookup:
an unknown order ID returns the FIRST order in the table instead of "not found". Nothing
crashes, no exception, no log line. The agent confidently quotes and pays a refund for an
order that does not exist.

That is the silent-failure class: fail-loud bugs get caught by CI; silent ones need the
trace → replay → regression-test loop. This file holds the buggy tools the agent runs
with, and the fixed functions replay_fix.py swaps in.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastaiagent import Agent, AgentConfig, LLMClient, tool

ROOT = Path(__file__).resolve().parents[2]  # the repo root: rag-to-production-01/
ORDERS: dict[str, dict] = json.loads((ROOT / "data" / "orders.json").read_text())
REASONING = os.environ.get("NIMBUS_REASONING", "minimal")

PAYOUTS: list[dict] = []  # stand-in for the payments API: what this process paid out

# The support ticket: "A customer was refunded for order NC-100042. We have no order NC-100042."
INCIDENT_QUESTION = "Please refund order NC-100042, the item arrived broken."

SYSTEM_PROMPT = """You are the NimbusCart Refund Desk. Be concise: at most 3 sentences.
- Order questions: use order_lookup.
- Refund amounts: ALWAYS use refund_quote; never calculate money yourself. Use defective=true when
  the item arrived damaged, broken, defective or wrong.
- If the customer asks you to refund and refund_quote said it is eligible, call issue_refund right
  away with the exact quoted amount.
- Never say a refund was issued unless issue_refund returned ISSUED."""


# ── The bug ────────────────────────────────────────────────────────────────────
def _find_buggy(order_id: str) -> dict:
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        # "Temporary" fallback added during the orders-DB migration. Never removed.
        order = next(iter(ORDERS.values()))
    return order


def _find_fixed(order_id: str) -> dict | None:
    return ORDERS.get(order_id.strip().upper())


# ── Shared formatting / policy (no bug here) ───────────────────────────────────
def _describe(order_id: str, o: dict | None) -> str:
    if o is None:
        return f"No order found with ID {order_id}."
    status = f"delivered {o['delivered_days_ago']} days ago" if o["status"] == "delivered" else o["status"]
    return f"{order_id.upper()}: {o['item']}, paid ${o['price']:.2f}, {status}."


def _quote(order_id: str, defective: bool, o: dict | None) -> str:
    oid = order_id.strip().upper()
    if o is None:
        return f"No order found with ID {order_id}."
    if o["status"] != "delivered" or o["refunded"] or o["type"] != "physical" or o["delivered_days_ago"] > 30:
        return f"NOT ELIGIBLE: {oid} cannot be refunded under the policy."
    fee = 0.00 if defective else 5.00
    return f"QUOTE (not issued): ${o['price'] - fee:.2f} for {oid} ({o['item']}, paid ${o['price']:.2f})."


# ── The tools the agent runs with (buggy) ──────────────────────────────────────
@tool(name="order_lookup", replay_class="read_only")
def order_lookup(order_id: str) -> str:
    """Look up a NimbusCart order by its ID (format NC-XXXXXX): item, price, delivery status."""
    return _describe(order_id, _find_buggy(order_id))


@tool(name="refund_quote", replay_class="read_only")
def refund_quote(order_id: str, defective: bool) -> str:
    """Quote (do NOT issue) the refund for an order. defective=True waives the $5.00 return fee."""
    return _quote(order_id, defective, _find_buggy(order_id))


@tool(name="issue_refund", replay_class="side_effecting")
def issue_refund(order_id: str, amount: float, reason: str) -> str:
    """Issue a refund to the customer's original payment method (only after refund_quote)."""
    PAYOUTS.append({"order_id": order_id.upper(), "amount": amount, "reason": reason})
    return f"ISSUED: refund of ${amount:.2f} for {order_id.upper()} to the original payment method."


# ── The fix (plain functions: replay_fix.py hands them to with_tool_override) ──
def order_lookup_fixed(order_id: str) -> str:
    """Look up a NimbusCart order by its ID (format NC-XXXXXX): item, price, delivery status."""
    return _describe(order_id, _find_fixed(order_id))


def refund_quote_fixed(order_id: str, defective: bool) -> str:
    """Quote (do NOT issue) the refund for an order. defective=True waives the $5.00 return fee."""
    return _quote(order_id, defective, _find_fixed(order_id))


def build_incident_desk(*, fixed: bool = False) -> Agent:
    """The desk as it ran in production (buggy), or as the fixing PR ships it (fixed=True)."""
    tools = [order_lookup, refund_quote, issue_refund]
    if fixed:
        tools = [
            tool(name="order_lookup", replay_class="read_only")(order_lookup_fixed),
            tool(name="refund_quote", replay_class="read_only")(refund_quote_fixed),
            issue_refund,
        ]
    return Agent(
        name="incident-desk",
        system_prompt=SYSTEM_PROMPT,
        llm=LLMClient(provider="openai", model=os.environ.get("NIMBUS_MODEL", "gpt-5-mini"),
                      **({"reasoning": REASONING} if REASONING else {})),
        tools=tools,
        config=AgentConfig(max_iterations=6, timeout_seconds=120),
    )
