# Lab 2 — The SDK's options, on the agent you built  ⏱️ 20 min

**Goal:** see what the SDK gives you *around* an agent, everything production needs
that a prompt can't do. Each example is one runnable file on the same Refund Desk, and
each is a one- or two-line change to it.

`desk.py` is the Refund Desk from Lab 1 plus `issue_refund`, which **pays out** and
**pauses for a supervisor** above $50. The same file is in every lab folder from here on.

```
                          ┌─ 2a LLMClient(provider=…, fallbacks=[…], reasoning=…)      any model, survive outages
                          ├─ 2b agent.astream(...)  → ToolCallStart · PartialOutput · Paused   live progress
   customer ──► Refund ───┼─ 2c fa.interrupt() + SQLiteCheckpointer → resume in ANY process     human approval
                Desk      ├─ 2d Memory(user_id=lambda ctx: ...)                                  per-user memory
                          ├─ 2e ToolBudget · RedactPII · AgentConfig(max_cost_usd, timeout) · cancel   limits
                          ├─ 2f agent.as_mcp_server()  /  MCPTool.from_server()               MCP, both ways
                          ├─ 2g Supervisor(workers=[Worker(...), ...])                          teams
                          ├─ 2h agent.run([text, Image.from_file(...)])                         multimodal
                          └─ 2i fastaiagent skills install                                      your coding assistant
```

## The 20 minutes
1. **Tour (4 min, facilitator):** run **2c** live: pause → `fastaiagent list-pending` → resume in a new process → paid exactly once.
2. **Pick two (8 min each):** any two from the menu below. Run them, read the code (each is under 80 lines), change one thing.

Run everything **from the repo root** (`rag-to-production-01/`). Every example takes **under 30 s**.

---

## The menu

### 2a · Any model, one line: providers, fallbacks, the reasoning dial
`python labs/lab2_sdk_options/providers_and_fallbacks.py`
```python
build_desk(llm=LLMClient(provider="anthropic", model="claude-haiku-5-5"))      # nothing else changes
LLMClient(provider="openai", model="gpt-5-mini", max_retries=1,
          fallbacks=[LLMClient(provider="anthropic", model="claude-haiku-5-5")])
LLMClient(provider="openai", model="gpt-5-mini", reasoning="minimal")          # | low | medium | high
```
✅ You should see (real run; a provider is skipped if its key is not set):
```
openai/gpt-5-mini              2.9s  $0.00052  refund_quote[{'order_id': 'NC-100001', 'defective': True}]
anthropic/claude-haiku-5-5     1.9s  $0.00047  refund_quote[{'order_id': 'NC-100001', 'defective': True}]
openai/gpt-5-mini failed (ConnectError); falling back to anthropic/claude-haiku-5-5
primary DOWN → anthropic/claude-haiku-5-5   4.0s  $0.00047  ...
reasoning=minimal   2.9s  $0.00051
reasoning=low       4.5s  $0.00077
reasoning=medium    9.4s  $0.00139      ← same answer, 3× the latency
```
**Teaches:** tools, KB and typed output are provider-independent. `fallbacks=` covers rate limits, 5xx, timeouts, dead connections and context overflow. It does **not** cover a 4xx such as an expired key or a depleted balance (we hit Gemini's `402 RESOURCE_EXHAUSTED`), so monitor those yourself. `llm.model_info` tells you the context window and vision support.

### 2b · Streaming: progress while the agent works
`python labs/lab2_sdk_options/streaming.py`
```python
async for event in desk.astream(question):
    if isinstance(event, ToolCallStart): ...   # "→ calling refund_quote …"
    if isinstance(event, PartialOutput): ...   # the typed DeskReply so far: stream event.data["answer"]
    if isinstance(event, Paused): ...          # the LAST event of a run waiting for approval
```
✅ You should see:
```
  → calling refund_quote …
    refund_quote({'order_id': 'NC-100003', 'defective': False})
  Desk: Your refund quote is $34.00 (originally paid $39.00; $5.00 return fee). ...
  [first words of the answer after 1.8s; finished after 2.6s]
  ...
  ⏸  Paused: refund_approval {'order_id': 'NC-100004', 'amount': 329.0, ...}
```
**Teaches:** with `output_type`, stream `PartialOutput` (the typed reply as it forms), not `TextDelta` (raw JSON tokens). A stream that pauses ends with `Paused`, not `StreamDone`.

### 2c · Human approval that survives a restart ⭐ the tour
```bash
python labs/lab2_sdk_options/human_approval.py      # the $329 refund pauses; the process exits
fastaiagent list-pending                             # the pause, read from .fastaiagent/local.db
python labs/lab2_sdk_options/resume_approval.py      # a NEW process approves → pays once
```
The code that pauses is in `desk.py`'s `issue_refund`:
```python
decision = fa.interrupt(reason="refund_approval", context={"order_id": oid, "amount": amount})
if not decision.approved: return "DECLINED: ..."
paid = pay_out(oid, amount)              # @idempotent: a re-executed resume never pays twice
```
✅ You should see:
```
⏸  PAUSED for refund_approval: {'order_id': 'NC-100004', 'amount': 329.0, ...}  (execution_id=lab2-refund-NC-100004-086f6a)
payouts for NC-100004 = []   ← nothing is paid while it waits
...
Resuming lab2-refund-NC-100004-086f6a with approved=True …
  [refund · refund=issued · human=False] I issued a $329.00 refund for NC-100004 (4K Monitor) ...
A second resume of the same run (a double-click, a retried webhook):
  AlreadyResumed: Agent execution 'lab2-refund-NC-100004-086f6a' has no pending interrupt to claim ...
payouts for NC-100004 = 1   ← exactly once
```
**Or use the SDK CLI** instead of `resume_approval.py` (it takes `module:attr`, so put the folder on the path):
```bash
PYTHONPATH=labs/lab2_sdk_options fastaiagent resume <execution_id> --runner human_approval:desk \
  --value '{"approved": false, "metadata": {"reason": "photo shows no damage"}}'
```
**Teaches:** the pause is **data in a database**, not a thread waiting in memory, so deploys and crashes don't lose it. In production the checkpointer is Postgres (Lab 6), and the supervisor's "Approve" button calls `resume`.
The demo keeps its own ledger (`.nimbus/lab2_approval_payouts.jsonl`, reset each time you run `human_approval.py`) because `issue_refund` refuses a second refund for the same order.

### 2d · Memory in a multi-user service
`python labs/lab2_sdk_options/memory_per_user.py`
```python
build_desk(memory=AgentMemory())                                   # ✗ one window for the whole process
build_desk(memory=Memory(user_id=lambda ctx: ctx.state.user_id))   # ✓ one window per user
desk.run(text, context=RunContext(state=Session(user_id="bob")))   # the request says who is asking
```
✅ You should see the leak, then the fix:
```
── AgentMemory(): one window shared by every user
    bob: Hi, I'm Bob. Which order did I tell you about, and what's my name?
   desk: ... you previously identified as Alice with order NC-100004 ...      ← Alice's data, shown to Bob
── Memory(user_id=...): one window per user
   desk: ... you haven't provided an order ID in this session ...
```
**Teaches:** the agent object is shared by every request a server handles. Memory must be keyed by the caller.

### 2e · Limits: middleware, budgets, timeouts, cancel
`python labs/lab2_sdk_options/middleware_and_limits.py`
```python
build_desk(middleware=[ToolBudget(max_calls=2), RedactPII()],
           config=AgentConfig(max_cost_usd=0.0001, timeout_seconds=2))
desk.cancel(execution_id)
```
✅ You should see:
```
── ToolBudget(max_calls=2)          tools run: ['refund_quote', 'refund_quote']   blocked: ['refund_quote']   stop_reason='tool_budget'
── RedactPII()                      customer typed : ... my email is alice@example.com ...
                                    model received : ... my email is [REDACTED] ...
── max_cost_usd=0.0001              spent $0.000363   stop_reason='max_cost_usd'   (checked after each model call)
── timeout_seconds=2                AgentTimeoutError: agent 'refund-desk' passed timeout_seconds=2
── cancel('lab2-cancel-demo')       True → status='cancelled'
```
**Teaches:** limits live in code, not in the prompt. "Model received" is read from the run's **trace**. That trace still holds the raw input, which Lab 6 handles with `FASTAIAGENT_TRACE_PAYLOADS=0`.

### 2f · MCP, both ways
```bash
fastaiagent mcp serve labs/lab2_sdk_options/mcp_server.py:desk     # the desk as an MCP server (stdio)
python labs/lab2_sdk_options/mcp_client.py                         # another agent uses it over MCP
```
```python
desk.as_mcp_server(transport="stdio")                                  # serve
MCPTool.from_server(command=["fastaiagent", "mcp", "serve", ".../mcp_server.py:desk"], env={...})  # use
```
✅ You should see:
```
Tools on the server: ['nimbus_refund_desk']
Concierge tool calls: ['nimbus_refund_desk']
Concierge: You're eligible for a $34.00 refund for the NC-100003 USB-C hub; ...
```
The first start downloads the embedding model once (~5 s). A refund that pauses comes back to the MCP client as an **error naming the paused run** (`paused: refund_approval; execution_id=…`), not as a fake "done".
Add it to Claude Code (from the repo root): `claude mcp add -e OPENAI_API_KEY=$OPENAI_API_KEY nimbus-refund-desk -- $(pwd)/.venv/bin/fastaiagent mcp serve $(pwd)/labs/lab2_sdk_options/mcp_server.py:desk`
**Teaches:** keep `expose_tools=False` (the default). With `True`, any MCP client could call `issue_refund` directly and skip the agent's policy.

### 2g · A team: Supervisor + Workers
`python labs/lab2_sdk_options/team_supervisor.py`
```python
Supervisor(name="nimbus-support", llm=make_llm(), workers=[
    Worker(agent=build_desk(), role="refunds", description="Order lookups, refund quotes and refunds."),
    Worker(agent=help_center, role="help_center", description="Shipping, accounts and error codes."),
])
```
✅ You should see the honest comparison (real runs):
```
── Supervisor + 2 workers         12.0–15.9s   4–7k tokens   $0.0018–0.0023
── One agent (the Refund Desk)     4.9s        3–5k tokens   $0.0008–0.0012
```
In one run the supervisor also offered "a replacement or store credit". No policy in the KB says that.
**Teaches:** a team is ~3× the latency and ~2× the cost, and every hop is one more place to hallucinate. Use one when specialists really differ (tools, permissions, models, owners), and evaluate the *composed* system (Lab 3).

### 2h · Multimodal: a damage photo instead of typed details
`python labs/lab2_sdk_options/multimodal_damage_photo.py [your_photo.jpg]`
```python
desk.run(["This is what arrived. How much would I get back?", Image.from_file(PHOTO)])
```
✅ You should see (the photo is `assets/damaged_monitor.jpg`, a synthetic cracked monitor with a shipping label):
```
  [refund · refund=pending_approval · human=False] The monitor is eligible for a full refund of $329.00 (defective item). ...
  args=[{'order_id': 'NC-100004'}, {'order_id': 'NC-100004', 'defective': True}]
```
The model read the order ID off the label and chose `defective=True` from the crack.
⚠️ Look closer: it says `pending_approval`, but `issue_refund` never ran, so nothing is pending. That's an unearned claim Lab 3's scorer doesn't catch yet.

### 2i · Teach your coding assistant the SDK
See [`coding_assistant.md`](coding_assistant.md): `fastaiagent skills install --tool claude`, then
`python .claude/skills/fastaiagent-sdk/scripts/check_imports.py labs/lab2_sdk_options/*.py` → `0 error(s)`.

---

## Common errors
| You see | Fix |
|---|---|
| `[tip] Run labs from the repo root` | `cd rag-to-production-01` and run `python labs/lab2_sdk_options/<file>.py` |
| `No pending Lab 2 refund. Run human_approval.py first.` | Run `human_approval.py`, then `resume_approval.py` |
| `AlreadyResumed: ... has no pending interrupt to claim` | That run was already approved or declined. That's the exactly-once guarantee working |
| `fastaiagent resume ... --runner labs/.../human_approval.py:desk` → `Cannot import module` | `resume` takes `module:attr`: `PYTHONPATH=labs/lab2_sdk_options fastaiagent resume <id> --runner human_approval:desk` |
| `NOT ELIGIBLE: NC-100004 was already refunded` | One refund per order: run `human_approval.py` again (it resets the demo ledger) |
| MCP client: `FastEmbed is required` / `Connection closed` | The server started with a different Python. Use this venv's `fastaiagent`: activate the venv, or see `mcp_client.py` |
| `✗ provider error RESOURCE_EXHAUSTED` / 401 for one provider | That provider's key or billing; the other providers still run |

## Talking points
- **Production is everything around the prompt:** approvals, limits, memory isolation, fallbacks, streaming, protocols. Each is one argument on the same `Agent`.
- **A pause is data, not a waiting thread.** `interrupt()` + a checkpointer means a deploy in the middle of an approval loses nothing, and `AlreadyResumed` means a double-click pays once.
- **Measure before you add a team.** Ours was ~3× slower and offered a "store credit" no policy mentions.
- **The trace shows what the model really saw** (2e): use it to prove a control works, not to assume it.

## More to try
- 2c: run `resume_approval.py` in two terminals at the same moment. One wins, the other gets `AlreadyResumed`, and the ledger has one payout (we tried it).
- 2a: `LLMClient(..., cache=True)` with Claude: prompt caching, priced separately in `result.cost`.
- 2b: stream a `Supervisor`, then a `Swarm` (`HandoffEvent` marks agent switches).
- 2d: `Memory(user_id=..., learn=make_llm())` extracts durable facts per user (see the SDK's `examples/100_memory_in_production.py`).
- 2h: extend Lab 3's `no_unearned_claims` to fail `pending_approval` when `issue_refund` didn't run.
