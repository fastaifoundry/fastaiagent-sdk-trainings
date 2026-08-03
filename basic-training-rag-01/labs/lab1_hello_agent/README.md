# Lab 1 — Hello support agent + your first tool  ⏱️ 25 min

**Goal:** build the smallest real agent — an LLM with a system prompt and one tool — and watch it decide to call the tool.

## The mental model
```
Agent  =  LLMClient  +  system_prompt  +  tools[]
result =  agent.run("...")   →   result.output / result.tool_calls / result.trace_id
```
Two things to remember (they trip up everyone coming from other SDKs):
- The instructions parameter is **`system_prompt`**, not `instructions`.
- There is **no `Runner`** — you call **`.run()` directly on the agent**.
- `@tool` is **always called with `()`** → `@tool()`.

## Steps
1. Open `starter.py`.
2. **TODO 1** — add `@tool()` above `order_status`. The docstring + type hints become the tool's schema automatically.
3. **TODO 2** — build the `Agent(...)` with the four fields shown in the comment.
4. **TODO 3** — it's already written; just make sure `support_agent` is a real agent now.
5. Run it: `python starter.py`

## ✅ You should see
- An answer that mentions the **Wireless Mouse** and **shipped / 2 days** (the model called your tool).
- `Tools : ['order_status']` — proof the LLM chose to call the tool.
- A `Trace :` id — **jot this down**, we open it in the Local UI in Lab 4.

## Try it
- Ask about `NC-100003` (delivered) and an unknown id like `NC-999999`.
- Ask something with no order id ("what are your shipping times?") — notice the tool is *not* called. That's what Lab 2 fixes.
