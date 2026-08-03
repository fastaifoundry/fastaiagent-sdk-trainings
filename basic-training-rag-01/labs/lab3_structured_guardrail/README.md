# Lab 3 — Structured output + a guardrail  ⏱️ 25 min

**Goal:** turn the chatbot into something production code can trust — a **typed
reply** you can route on, and a **guardrail** that blocks personal data from leaking.

## Two upgrades
1. **`output_type=SupportReply`** — instead of a text blob, every turn returns a typed
   Pydantic object (`category`, `answer`, `needs_human`). Read it from `result.parsed`.
   The SDK re-asks the model automatically if the JSON doesn't validate.
2. **`guardrails=[no_pii(position=output)]`** — scans the reply and **raises
   `GuardrailBlockedError`** if it contains PII (emails, cards, phone numbers).

## Steps
1. Open `starter.py`.
2. **TODO 1** — give `SupportReply` its three fields.
3. **TODO 2** — add `output_type=SupportReply` to the agent.
4. **TODO 3** — add `guardrails=[no_pii(position=GuardrailPosition.output)]`.
5. Run: `python starter.py`

## ✅ You should see
- `parsed:` printing a real `SupportReply(category=..., needs_human=False, answer=...)`.
- The guardrail test printing **`BLOCKED by no_pii guardrail ✅ → PII detected: email`** —
  because the agent tried to return the support email from the KB, and `no_pii` caught it.

## Talking point
That block is a *feature*, not a bug: the guardrail is **literal** — it catches **any**
email, even your own support address. In production you tune what counts as PII
(allowlists, positions, block vs. redact). We'll see every guardrail firing visually in
the Local UI next.
