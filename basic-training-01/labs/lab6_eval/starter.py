"""Lab 6 — Evaluate the agent.

Fill in the TODOs, then run:  python starter.py
Then open the Local UI → /evals.
"""

from pathlib import Path

from fastaiagent import Agent, LLMClient, tool
from fastaiagent.eval import Dataset, Scorer, ScorerResult, evaluate
from fastaiagent.eval.builtins import Contains
from fastaiagent.kb import LocalKB

BASE = Path(__file__).resolve().parents[2]
KB_DIR = BASE / "data" / "kb"
CASES = BASE / "data" / "eval_cases.jsonl"

kb = LocalKB(name="nimbus-help", path="/tmp/nimbus-kb")
if kb.status()["chunk_count"] == 0:
    for md in sorted(KB_DIR.glob("*.md")):
        kb.add(md.read_text())


@tool()
def order_status(order_id: str) -> str:
    """Look up a NimbusCart order by its ID."""
    return "Use the knowledge base for policy questions."


support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's support assistant. Use the knowledge-base search tool to "
        "answer policy questions concisely; if you can't find it, say you're not sure."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status, kb.as_tool()],
)


# TODO 1: write the function evaluate() will call for each row.
#   It takes the input string and returns the agent's answer text.
def answer(input_text: str) -> str:
    ...  # <-- return support_agent.run(input_text).output


# TODO 2: write a custom scorer that fails answers containing "not sure" / "don't know".
#   Use the @Scorer.code("gave_answer") decorator and return a ScorerResult(score=, passed=).
@Scorer.code("gave_answer")
def gave_answer(input: str, output: str, expected: str | None = None) -> ScorerResult:
    ...  # <-- replace


if __name__ == "__main__":
    # TODO 3: load the dataset from the JSONL file.
    dataset = None  # <-- Dataset.from_jsonl(str(CASES))

    # TODO 4: run evaluate() with the Contains() and gave_answer scorers.
    results = evaluate(
        agent_fn=answer,
        dataset=dataset,
        scorers=[Contains(), gave_answer],
    )
    print(results.summary())
