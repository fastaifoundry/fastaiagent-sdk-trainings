"""Easy Lab 5 · Replay: fix a bad run and keep it as a test.

The agent quoted a refund for an order that does not exist. Nothing crashed. Find the
step that went wrong in the trace, rerun from there with the fix, save it as a test.

Run from the repo root:   python labs_easy/lab5_replay.py
"""

from fastaiagent import Agent, LLMClient, tool
from fastaiagent.trace.replay import Replay

llm = LLMClient(provider="openai", model="gpt-5-mini", reasoning="minimal")
ORDERS = {"NC-100001": {"item": "Wireless Mouse", "price": 24.00}}


# The bug: for an unknown order, someone made the lookup fall back to the first order.
@tool(name="refund_quote", replay_class="read_only")
def refund_quote(order_id: str) -> str:
    """Quote the refund for an order."""
    order = ORDERS.get(order_id.upper()) or next(iter(ORDERS.values()))  # ← the bug
    return f"QUOTE: ${order['price']:.2f} for {order_id} ({order['item']})."


# The fix: an unknown order is an unknown order.
def refund_quote_fixed(order_id: str) -> str:
    """Quote the refund for an order."""
    order = ORDERS.get(order_id.upper())
    if order is None:
        return f"No order found with ID {order_id}."
    return f"QUOTE: ${order['price']:.2f} for {order_id} ({order['item']})."


desk = Agent(
    name="easy-desk-incident",
    system_prompt=(
        "You are the NimbusCart Refund Desk. Always get the amount from the tool. "
        "Tell the customer the result in one plain sentence."
    ),
    llm=llm,
    tools=[refund_quote],
)

if __name__ == "__main__":
    question = "My order NC-100042 arrived broken. How much would I get back?"  # there is no NC-100042

    # 1. The bad run. Every run is traced automatically.
    bad = desk.run(question)
    print(f"Q: {question}\nA: {bad.output}\n   trace: {bad.trace_id}")

    # 2. Open the trace and find the step where the tool lied.
    #    A trace is a list of numbered steps. The SDK names a tool's step "tool." plus the
    #    tool's name, so our refund_quote shows up as "tool.refund_quote".
    replay = Replay.load(bad.trace_id)
    for step in replay.step_through():
        if step.span_name == "tool.refund_quote":
            print(f"\nstep {step.step}: {step.span_name} → {step.attributes.get('tool.result')}")
            lying_step = step.step

    # 3. Go back to that step, swap in the fixed tool, and run again from there.
    result = (
        replay.fork_at(step=lying_step)
        .with_tool_override("refund_quote", refund_quote_fixed)
        .rerun()
    )
    print(f"\nBEFORE: {result.original_output}")
    print(f"AFTER : {result.new_output}")

    # 4. Keep it: the incident becomes a test case. evaluate() from Lab 3 can run this file.
    result.save_as_test(
        "labs_easy/regressions.jsonl",
        input=question,
        expected_output="No order NC-100042 exists.",
    )
    print("\nSaved to labs_easy/regressions.jsonl")
