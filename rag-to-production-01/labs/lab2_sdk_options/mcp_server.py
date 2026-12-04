"""Lab 2f · Serve the Refund Desk over MCP (Model Context Protocol).

One line turns the agent into an MCP server. Claude Code, Claude Desktop, Cursor, or
another team's agent can then call the Refund Desk as a tool.

Two ways to serve it (stdio):
    python labs/lab2_sdk_options/mcp_server.py
    fastaiagent mcp serve labs/lab2_sdk_options/mcp_server.py:desk      # the SDK CLI, no main() needed

Try it as a client:   python labs/lab2_sdk_options/mcp_client.py
"""

from __future__ import annotations

import asyncio

from desk import build_desk

# MCP clients see ONE tool, named after the agent: they ask the desk, the desk decides.
desk = build_desk(name="nimbus_refund_desk")

if __name__ == "__main__":
    # expose_tools=False (the default): clients cannot call issue_refund directly,
    # so every refund still goes through the agent's policy and the approval step.
    asyncio.run(desk.as_mcp_server(transport="stdio").run())
