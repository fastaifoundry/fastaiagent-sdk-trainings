"""Lab 2f · Call the Refund Desk over MCP from another agent.

`MCPTool.from_server(command=[...])` starts the MCP server as a subprocess (stdio), lists
its tools, and returns them as ordinary SDK tools: any agent can use them.

Run from the repo root:   python labs/lab2_sdk_options/mcp_client.py
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from desk import make_llm

from fastaiagent import Agent, MCPTool

SERVER = Path(__file__).with_name("mcp_server.py")

if __name__ == "__main__":
    # A stdio server starts with a minimal environment: pass on the key it needs.
    env = {"OPENAI_API_KEY": os.environ["OPENAI_API_KEY"]}

    # The SDK CLI form; `[sys.executable, str(SERVER)]` works the same way. Use the CLI of
    # THIS environment, not whichever `fastaiagent` is first on PATH.
    fastaiagent_cli = shutil.which("fastaiagent", path=str(Path(sys.executable).parent)) or "fastaiagent"
    tools = MCPTool.from_server(command=[fastaiagent_cli, "mcp", "serve", f"{SERVER}:desk"], env=env)
    print("Tools on the server:", [t.name for t in tools])

    # A "store concierge" agent from another team. It knows nothing about refunds:
    # it delegates to the Refund Desk through MCP.
    concierge = Agent(
        name="store-concierge",
        system_prompt="You are the NimbusCart store concierge. For anything about refunds or orders, ask the refund desk tool. Answer in one sentence.",
        llm=make_llm(),
        tools=tools,
    )
    result = concierge.run("My USB-C hub NC-100003 works fine but I don't need it. How much would I get back?")
    print("Concierge tool calls:", [tc["tool_name"] for tc in result.tool_calls])
    print("Concierge:", result.output)
    print(f"{result.latency_ms / 1000:.1f}s")
