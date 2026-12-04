# Lab 2i · Teach your coding assistant the SDK

Coding assistants (Claude Code, Cursor, Codex, …) learned most libraries from old code
on the internet. For a fast-moving SDK, that means plausible-looking calls that no longer
exist. The SDK ships **Agent Skills**: instructions plus reference pages for the *current*
API, the mistakes assistants make, and a checker script.

## Install (one command, in your project)
```bash
fastaiagent skills list                            # what's packaged with your installed version
fastaiagent skills install --tool claude           # → .claude/skills/   (Claude Code)
fastaiagent skills install --tool agents           # → .agents/skills/   (Codex, Cursor and other AGENTS.md readers)
fastaiagent skills install --user                  # for every project, in ~/.claude/skills and ~/.agents/skills
fastaiagent skills install --force                 # after `pip install -U fastaiagent`: refresh the copy
```
✅ You should see two skills:
- `fastaiagent-sdk`: writing, testing, evaluating and debugging code that imports `fastaiagent`
- `fastaiagent-studio`: building agents in Agent Studio (needs the platform)

`.claude/skills/fastaiagent-sdk/` holds `SKILL.md`, `references/` (agents, tools, evals,
guardrails, teams, testing, platform, what changed) and `scripts/check_imports.py`.

## Check code against the installed SDK
```bash
python .claude/skills/fastaiagent-sdk/scripts/check_imports.py labs/lab2_sdk_options/*.py
# checked 11 file(s): 0 error(s), 0 warning(s)
```
It catches imports and names that don't exist in *your* installed version: the typical
hallucination. Ask your assistant to run it on whatever it writes.

## Prompts to try in Claude Code (from the repo root)
- "Add a `tool_call` guardrail to the Refund Desk that blocks `issue_refund` when the amount is higher than the order's price."
- "Write a pytest that runs `data/eval/cases.jsonl` with the fastaiagent pytest plugin and fails under 85% case pass rate."
- "Our `DeskReply` says `pending_approval` even when `issue_refund` never ran. Extend Lab 3's `no_unearned_claims` scorer to catch it."
- "Serve `labs/lab6_deploy/agent.py:agent` with `fastaiagent agent serve` and show me a curl that resumes a paused refund."

Then compare: same prompt with the skill uninstalled (`rm -rf .claude/skills/fastaiagent-*`).

## Talking point
The skill is versioned with the SDK: `pip install -U fastaiagent && fastaiagent skills install --force`
keeps your assistant's knowledge in step with the code you actually run.
