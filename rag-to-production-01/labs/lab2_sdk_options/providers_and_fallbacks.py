"""Lab 2a · Any model, one line: providers, fallbacks, and the reasoning dial.

The agent (tools, KB, typed reply) does not change. Only the LLMClient does:

    LLMClient(provider="openai" | "anthropic" | "gemini" | ..., model=...)
    LLMClient(..., max_retries=2, fallbacks=[LLMClient(...)])   survive an outage
    LLMClient(..., reasoning="minimal" | "low" | "medium" | ...) how hard it thinks
    llm.model_info                                               what the model can do

Each provider runs only if its key is set (OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY).
Run from the repo root:   python labs/lab2_sdk_options/providers_and_fallbacks.py
"""

from __future__ import annotations

import os

from desk import build_desk, use_sandbox_ledger

from fastaiagent import LLMClient
from fastaiagent._internal.errors import LLMProviderError  # the import path the SDK docs use

QUESTION = "My mouse NC-100001 arrived broken. How much would I get back?"


def ask(llm: LLMClient, label: str) -> None:
    result = build_desk(llm=llm).run(QUESTION)
    reply = result.parsed
    args = [tc["arguments"] for tc in result.tool_calls if tc["tool_name"] == "refund_quote"]
    print(f"  {label:34s} {result.latency_ms / 1000:5.1f}s  ${result.cost:.5f}  refund_quote{args}")
    print(f"  {'':34s} → {reply.answer[:100] if reply else result.output[:100]}")


def providers() -> None:
    print("── Same agent, three providers")
    lineup = [
        ("OPENAI_API_KEY", "openai", "gpt-5-mini", {"reasoning": "minimal"}),
        ("ANTHROPIC_API_KEY", "anthropic", "claude-haiku-5-5", {}),
        ("GEMINI_API_KEY", "gemini", "gemini-3.8-flash", {"reasoning": "minimal"}),
    ]
    for key, provider, model, extra in lineup:
        if not os.environ.get(key):
            print(f"  {provider}/{model}: skipped ({key} not set)")
            continue
        llm = LLMClient(provider=provider, model=model, **extra)
        info = llm.model_info
        print(f"  {provider}/{model}: context={info.context_window:,} tokens, vision={info.supports_vision}")
        try:
            ask(llm, f"{provider}/{model}")
        except LLMProviderError as exc:  # e.g. an expired key or exhausted credits on that account
            print(f"  {'':34s} ✗ provider error {exc.provider_code or ''}: {(exc.provider_message or str(exc))[:90]}")


def fallbacks() -> None:
    print("\n── Fallbacks: the primary is down, the backup answers")
    backup = LLMClient(provider="openai", model="gpt-5-mini", reasoning="minimal")
    if os.environ.get("ANTHROPIC_API_KEY"):  # a different provider survives a provider-wide outage
        backup = LLMClient(provider="anthropic", model="claude-haiku-5-5")
    primary = LLMClient(
        provider="openai",
        model="gpt-5-mini",
        base_url="http://127.0.0.1:9/v1",  # nothing listens here: simulates an outage
        max_retries=1,  # retry the primary once, then fall back
        fallbacks=[backup],  # rate limits, 5xx, timeouts, dead connections, context overflow
    )
    ask(primary, f"primary DOWN → {backup.provider}/{backup.model}")


def reasoning_dial() -> None:
    print("\n── The reasoning dial (gpt-5-mini): latency and cost vs effort")
    for effort in ("minimal", "low", "medium"):
        ask(LLMClient(provider="openai", model="gpt-5-mini", reasoning=effort), f"reasoning={effort}")


if __name__ == "__main__":
    use_sandbox_ledger()  # a demo: never touch the real payments ledger
    providers()
    fallbacks()
    reasoning_dial()
