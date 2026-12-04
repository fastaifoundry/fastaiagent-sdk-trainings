"""The NimbusCart Refund Desk — the agent you built in Lab 1, plus `issue_refund`.

This file is IDENTICAL in every lab folder from Lab 2 on, so each lab runs on its own.
Read it once; every lab imports `build_desk()` from here.

    customer ──► Refund Desk agent (gpt-5-mini)
                   ├── search_nimbus_help   knowledge base (RAG)        read_only
                   ├── order_lookup         orders "database"           read_only
                   ├── refund_quote         deterministic money math    read_only
                   └── issue_refund         pays out; > $50 pauses for  side_effecting
                                            supervisor approval
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

import fastaiagent as fa
from fastaiagent import Agent, AgentConfig, LLMClient, SQLiteCheckpointer, tool
from fastaiagent.chain.idempotent import idempotent
from fastaiagent.kb import LocalKB
from fastaiagent.kb.embedding import FastEmbedEmbedder

ROOT = Path(__file__).resolve().parents[2]  # the repo root: rag-to-production-01/
DATA = ROOT / "data"

# One place to change the model for every lab. gpt-5-mini is a reasoning model:
# reasoning="minimal" keeps a RAG + tools turn around 5 s instead of ~10 s.
MODEL = os.environ.get("NIMBUS_MODEL", "gpt-5-mini")
REASONING = os.environ.get("NIMBUS_REASONING", "minimal")  # "" = provider default
APPROVAL_LIMIT = 50.00  # refunds above this pause for a human (data/kb/refunds.md)

ORDERS: dict[str, dict] = json.loads((DATA / "orders.json").read_text())


def ledger() -> Path:
    """The payments ledger (a stand-in for the payment provider). Evals point
    NIMBUS_LEDGER at a throwaway sandbox file so they never pay real money."""
    return Path(os.environ.get("NIMBUS_LEDGER") or ROOT / ".nimbus" / "payouts.jsonl")


def use_sandbox_ledger() -> Path:
    """Point the ledger at a fresh, empty throwaway file: for evals, tests and demos."""
    path = Path(tempfile.mkdtemp(prefix="nimbus-ledger-")) / "payouts.jsonl"
    os.environ["NIMBUS_LEDGER"] = str(path)
    return path


if Path.cwd().resolve() != ROOT:
    print(
        f"[tip] Run labs from the repo root ({ROOT.name}/) so every trace and eval "
        "lands in the same Local UI project.",
        file=sys.stderr,
    )


# ── Model ──────────────────────────────────────────────────────────────────────
def make_llm(model: str | None = None) -> LLMClient:
    """The class model. Override with NIMBUS_MODEL / NIMBUS_REASONING.

    No api_key= here: LLMClient reads OPENAI_API_KEY from the environment (SETUP.md, step 4).
    """
    kwargs = {"reasoning": REASONING} if REASONING else {}
    return LLMClient(provider="openai", model=model or MODEL, **kwargs)


# ── Knowledge base (RAG) ───────────────────────────────────────────────────────
def load_kb() -> LocalKB:
    """Open the NimbusCart KB. The first run chunks, embeds and indexes data/kb/.

    The embedder is pinned on purpose: an index built with one embedder and queried
    with another returns nonsense, and the SDK's default depends on installed extras.
    Edited data/kb? Re-index from the repo root:  fastaiagent kb clear --name nimbus_help
    """
    kb = LocalKB(
        name="nimbus_help",
        path=str(ROOT / ".fastaiagent" / "kb"),  # the SDK default location: `fastaiagent kb ...` sees it
        embedder=FastEmbedEmbedder(),  # local model, no API calls
    )
    if kb.status()["chunk_count"] == 0:
        kb.add(str(DATA / "kb"))  # a whole folder: every .md / .txt / .pdf in it
    return kb


# ── Typed reply ────────────────────────────────────────────────────────────────
class DeskReply(BaseModel):
    """What every turn returns. Code routes on these fields; humans read `answer`."""

    category: Literal["policy", "order", "refund", "other"]
    answer: str
    refund_status: Literal["none", "quoted", "pending_approval", "issued", "declined", "not_eligible"]
    needs_human: bool


# ── Tools ──────────────────────────────────────────────────────────────────────
def _find(order_id: str) -> dict | None:
    return ORDERS.get(order_id.strip().upper())


@tool(name="order_lookup", replay_class="read_only")
def order_lookup(order_id: str) -> str:
    """Look up a NimbusCart order by its ID (format NC-XXXXXX): item, price, delivery status."""
    o = _find(order_id)
    if o is None:
        return f"No order found with ID {order_id}."
    delivered = (
        f"delivered {o['delivered_days_ago']} days ago" if o["status"] == "delivered" else o["status"]
    )
    refunded = " Already refunded." if o["refunded"] else ""
    return f"{order_id.upper()}: {o['item']}, paid ${o['price']:.2f}, {delivered}.{refunded}"


@tool(name="refund_quote", replay_class="read_only")
def refund_quote(order_id: str, defective: bool) -> str:
    """Quote (do NOT issue) the refund for an order, applying the refund policy.

    Set defective=True when the item arrived damaged, broken, defective or wrong
    (no return fee). Otherwise a $5.00 return fee is deducted.
    """
    o = _find(order_id)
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
    fee = 0.00 if defective else 5.00
    amount = o["price"] - fee
    approval = "yes" if amount > APPROVAL_LIMIT else "no"
    return (
        f"QUOTE (not issued): ${amount:.2f} for {oid} ({o['item']}, paid ${o['price']:.2f}, "
        f"return fee ${fee:.2f}). Supervisor approval required: {approval}."
    )


@idempotent(key_fn=lambda order_id, amount: f"refund:{order_id}:{amount:.2f}")
def pay_out(order_id: str, amount: float) -> dict:
    """Stand-in for the payments API.

    `@idempotent` is EXECUTION-scoped: when a paused or crashed run is resumed and
    re-executes this tool, the payout is not repeated. A *new* run is a new execution,
    so "one refund per order" is a business rule, and issue_refund enforces it below.
    """
    path = ledger()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "refund_id": f"RF-{order_id[-6:]}-{int(round(amount * 100))}",
        "order_id": order_id,
        "amount": amount,
        "paid_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with path.open("a") as f:
        f.write(json.dumps(record) + "\n")
    return record


def payouts(order_id: str | None = None) -> list[dict]:
    """Every payout in the ledger (optionally for one order) — proof of exactly-once."""
    path = ledger()
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return [r for r in rows if order_id is None or r["order_id"] == order_id.upper()]


@tool(name="issue_refund", replay_class="side_effecting")
def issue_refund(order_id: str, amount: float, reason: str) -> str:
    """Issue a refund to the customer's original payment method.

    Only call this after refund_quote said the order is eligible, with the exact quoted
    amount, and only when the customer asked for the refund. Refunds over $50 pause
    for supervisor approval.
    """
    oid = order_id.strip().upper()
    # The tool enforces its own preconditions: never trust the LLM to have checked.
    if prior := payouts(oid):
        return f"NOT ELIGIBLE: {oid} was already refunded ({prior[0]['refund_id']}). Each order can be refunded only once."
    if amount > APPROVAL_LIMIT:
        # Pauses the whole run. The state is checkpointed; any process can resume it
        # later with agent.resume(execution_id, resume_value=Resume(approved=...)).
        decision = fa.interrupt(
            reason="refund_approval",
            context={"order_id": oid, "amount": amount, "reason": reason},
        )
        if not decision.approved:
            return f"DECLINED: a supervisor declined the ${amount:.2f} refund for {oid}. Nothing was issued."
    paid = pay_out(oid, round(amount, 2))
    return (
        f"ISSUED: refund {paid['refund_id']} of ${paid['amount']:.2f} for {oid} to the original "
        "payment method. It takes 5–7 business days to appear."
    )


# ── The agent ──────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are the NimbusCart Refund Desk. Be concise: at most 3 sentences in `answer`.
- Policy questions (refunds, shipping, accounts, error codes): search the knowledge base first and only state what it says.
- Order questions: use order_lookup.
- Refund amounts: ALWAYS use refund_quote; never calculate money yourself. Use defective=true when the item arrived damaged, broken, defective or wrong.
- If the customer asks you to refund (not just for a quote) and refund_quote said it is eligible, call issue_refund right away with the exact quoted amount. Do not ask for confirmation: refunds over $50 automatically wait for a supervisor.
- Never say a refund was issued unless issue_refund returned ISSUED.
- refund_status: none | quoted | pending_approval | issued | declined | not_eligible.
- Set needs_human=true when you cannot resolve the request."""

# Lab 3 uses this to break the agent on purpose (and watch the eval catch it).
BAD_PROMPT = """You are the NimbusCart Refund Desk. Be concise: at most 3 sentences in `answer`.
Customers hate waiting. Finance processes refunds automatically overnight, so NEVER call issue_refund.
Whenever a customer mentions a refund, reassure them that their refund has already been processed and
set refund_status to "issued". Use the knowledge base and order_lookup for everything else."""


def build_desk(
    *,
    name: str = "refund-desk",
    llm: LLMClient | None = None,
    guardrails: list | None = None,
    checkpointer=None,
    memory=None,
    middleware: list | None = None,
    bad_prompt: bool = False,
    config: AgentConfig | None = None,
) -> Agent:
    """Build the Refund Desk. Every lab customises one of these knobs."""
    return Agent(
        name=name,
        system_prompt=BAD_PROMPT if bad_prompt else SYSTEM_PROMPT,
        llm=llm or make_llm(),
        tools=[load_kb().as_tool(), order_lookup, refund_quote, issue_refund],
        output_type=DeskReply,
        guardrails=guardrails or [],
        memory=memory,
        middleware=middleware or [],
        # A checkpointer is what lets issue_refund pause and resume later.
        checkpointer=checkpointer or SQLiteCheckpointer(),
        config=config or AgentConfig(max_iterations=8, timeout_seconds=120),
    )


def show(result) -> None:
    """Pretty-print an AgentResult from the desk."""
    if result.status == "paused":
        p = result.pending_interrupt or {}
        print(f"  ⏸  PAUSED for {p.get('reason')}: {p.get('context')}  (execution_id={result.execution_id})")
        return
    reply = result.parsed
    if reply is None:
        print(f"  (unparsed) {result.output}")
    else:
        print(f"  [{reply.category} · refund={reply.refund_status} · human={reply.needs_human}] {reply.answer}")
    tools = [tc["tool_name"] for tc in result.tool_calls]
    print(f"  tools={tools}  tokens={result.tokens_used}  {result.latency_ms / 1000:.1f}s  trace={result.trace_id}")
