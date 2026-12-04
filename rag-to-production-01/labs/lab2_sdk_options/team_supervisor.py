"""Lab 2g · A team: a Supervisor that delegates to specialist Workers.

    Supervisor(name, llm, workers=[Worker(agent=..., role=..., description=...)])

The supervisor reads the request, delegates each part to the right worker, and writes
one reply. Here: the Refund Desk (orders, refunds) plus a Help Center agent (shipping,
accounts, error codes) that only reads the knowledge base.

Then the honest comparison: the same question to the single Refund Desk, which already
has the KB. A team costs extra model calls; use one when the specialists really differ
(different tools, permissions, models or owners), not by default.

Run from the repo root:   python labs/lab2_sdk_options/team_supervisor.py
"""

from __future__ import annotations

from desk import build_desk, load_kb, make_llm, use_sandbox_ledger

from fastaiagent import Agent, Supervisor, Worker

QUESTION = (
    "My mouse NC-100001 arrived broken: how much would I get back? "
    "And how long does standard domestic shipping take for a replacement?"
)

if __name__ == "__main__":
    use_sandbox_ledger()  # a demo: never touch the real payments ledger
    help_center = Agent(
        name="help-center",
        system_prompt="Answer shipping, account and error-code questions from the knowledge base only. One or two sentences.",
        llm=make_llm(),
        tools=[load_kb().as_tool()],
    )
    team = Supervisor(
        name="nimbus-support",
        llm=make_llm(),
        workers=[
            Worker(agent=build_desk(), role="refunds", description="Order lookups, refund quotes and refunds."),
            Worker(agent=help_center, role="help_center", description="Shipping, accounts and error codes."),
        ],
        system_prompt=(
            "You lead NimbusCart support. Delegate each part of the request to the right worker, then write ONE reply "
            "to the customer in at most 3 sentences. Never mention workers or internal steps."
        ),
    )

    result = team.run(QUESTION)
    print(f"Customer: {QUESTION}\n")
    print(f"── Supervisor + 2 workers   {result.latency_ms / 1000:.1f}s  {result.tokens_used} tokens  ${result.cost:.5f}")
    print(f"  delegations: {[tc['tool_name'] for tc in result.tool_calls]}")
    print(f"  reply: {result.output}")

    single = build_desk().run(QUESTION)
    print(f"\n── One agent (the Refund Desk)   {single.latency_ms / 1000:.1f}s  {single.tokens_used} tokens  ${single.cost:.5f}")
    print(f"  tools: {[tc['tool_name'] for tc in single.tool_calls]}")
    print(f"  reply: {single.parsed.answer if single.parsed else single.output}")
