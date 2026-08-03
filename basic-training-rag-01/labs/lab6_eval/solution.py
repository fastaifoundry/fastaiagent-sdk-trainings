"""Lab 6 — Prove it works: evaluate the agent.

"It looked fine when I tried it" is not a test. Here we run the agent against a
dataset of questions with known-good answers and score every reply — the same
loop you'd wire into CI so a prompt change can't silently break things.

Run:  python solution.py
Then: fastaiagent ui   → open /evals to see this run.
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
    """Look up a NimbusCart order by its ID, e.g. 'NC-100001'."""
    return "Use the knowledge base for policy questions."


# The agent under test (plain text output so scorers can read result.output).
support_agent = Agent(
    name="nimbus-support",
    system_prompt=(
        "You are NimbusCart's support assistant. Use the knowledge-base search tool to "
        "answer policy questions. Answer concisely from the search results; if you can't "
        "find it, say you're not sure."
    ),
    llm=LLMClient(provider="openai", model="gpt-4o-mini"),
    tools=[order_status, kb.as_tool()],
)


# evaluate() calls this once per dataset row; it must take the input and return the output.
def answer(input_text: str) -> str:
    return support_agent.run(input_text).output


# A custom scorer: fail any answer that punts with "not sure" / "don't know".
@Scorer.code("gave_answer")
def gave_answer(input: str, output: str, expected: str | None = None) -> ScorerResult:
    """Pass when the agent actually answered instead of deflecting."""
    deflected = any(p in output.lower() for p in ("not sure", "don't know", "cannot help"))
    return ScorerResult(score=0.0 if deflected else 1.0, passed=not deflected)


if __name__ == "__main__":
    dataset = Dataset.from_jsonl(str(CASES))

    results = evaluate(
        agent_fn=answer,
        dataset=dataset,
        scorers=[Contains(), gave_answer],   # substring-match + our custom check
    )

    print(results.summary())
    print("\nOpen the Local UI and visit /evals to see this run with per-case detail.")
