# Lab 6 — Prove it works: evaluation  ⏱️ 30 min

**Goal:** the grand finale. "It worked when I tried it" is not a test. Run the agent
against a **dataset** of questions with known answers, **score** every reply, and see a
pass rate — the exact loop you'd put in CI so a prompt tweak can't silently break things.

## The idea
```
Dataset (inputs + expected)  →  evaluate(agent_fn, dataset, scorers)  →  pass rate + per-case detail
```
- **`agent_fn(input) -> str`** — a thin wrapper that runs your agent and returns its text.
- **Scorers** grade each reply:
  - `Contains()` — did the expected substring appear? (cheap, deterministic)
  - your own `@Scorer.code` — any Python rule you want (here: "did it actually answer?")
  - (bonus) LLM-judge / G-Eval scorers for fuzzy correctness — see `examples/81_g_eval.py`.

## Steps
1. Open `starter.py`. The agent and dataset file (`data/eval_cases.jsonl`) are ready.
2. **TODO 1** — implement `answer()` to run the agent and return `.output`.
3. **TODO 2** — implement the `gave_answer` scorer.
4. **TODO 3 / 4** — load the dataset with `Dataset.from_jsonl(...)` and run `evaluate(...)`.
5. Run: `python starter.py`

## ✅ You should see
```
contains:    avg=1.00 pass_rate=100% (6 cases)
gave_answer: avg=1.00 pass_rate=100% (6 cases)
```
Then run `fastaiagent ui` and open **`/evals`** — your run is there with every case,
its score, and a click-through to the trace that produced it.

## Make it fail on purpose (do this!)
- Add a case the KB can't answer, e.g. `{"input": "Do you ship to the Moon?", "expected": "Moon"}`,
  and re-run. Watch the pass rate drop — **that's the eval catching a gap.**
- Break the system prompt (delete "use the knowledge-base search tool") and re-run.
  This is why evals live in CI: they turn "the agent regressed" into a failing check.
