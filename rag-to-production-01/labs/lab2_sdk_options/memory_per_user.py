"""Lab 2d · Memory in a multi-user service: one conversation window PER USER.

An agent object is shared by every request a server handles. Its memory must be too,
so memory has to know WHICH user a turn belongs to.

    AgentMemory()                          one window for the whole process  → users see each other
    Memory(user_id=lambda ctx: ...)        one window per user, from the request's RunContext

Run from the repo root:   python labs/lab2_sdk_options/memory_per_user.py
"""

from __future__ import annotations

from dataclasses import dataclass

from desk import build_desk

from fastaiagent import AgentMemory, Memory, RunContext


@dataclass
class Session:
    """What your web framework knows about the request: the signed-in customer."""

    user_id: str


def conversation(desk, label: str) -> None:
    print(f"\n── {label}")

    def say(user: str, text: str) -> None:
        result = desk.run(text, context=RunContext(state=Session(user_id=user)))
        print(f"  {user:>5}: {text}")
        print(f"  {'desk':>5}: {result.parsed.answer if result.parsed else result.output}")

    say("alice", "Hi, I'm Alice. My order is NC-100004, the 4K monitor.")
    say("bob", "Hi, I'm Bob. Which order did I tell you about, and what's my name?")
    say("alice", "Which order did I mention?")


if __name__ == "__main__":
    # ✗ One window for everyone: fine for a notebook, a data leak in a server.
    conversation(build_desk(memory=AgentMemory()), "AgentMemory(): one window shared by every user")

    # ✓ One window per user. The user id comes from each request's RunContext.
    per_user = Memory(user_id=lambda ctx: ctx.state.user_id)
    conversation(build_desk(memory=per_user), "Memory(user_id=...): one window per user")
