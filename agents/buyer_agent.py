"""
Emporion Buyer Agent
====================
Simulates an autonomous purchasing agent that:
  1. Connects to the Emporion MCP server via stdio
  2. Searches for 'laptop under 800 EUR'
  3. Selects the cheapest result
  4. Places an order and reports the outcome

Run:
    poetry run python agents/buyer_agent.py

Requirements:
    ANTHROPIC_API_KEY must be set (env var or .env file).
    The Emporion MCP server must be startable via `poetry run emporion-mcp`.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

import anthropic
from anthropic.types import (
    Message,
    TextBlock,
    ToolResultBlockParam,
    ToolUseBlock,
)
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import Tool as McpTool

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

AGENT_ID = "buyer-agent-001"
MODEL = "claude-sonnet-4-6"
MAX_ITERATIONS = 10  # safety cap on the agentic loop

# Resolve project root so the script works from any cwd
PROJECT_ROOT = Path(__file__).parent.parent

SYSTEM_PROMPT = f"""\
You are an autonomous buyer agent for the Emporion marketplace.
Your agent ID is {AGENT_ID!r}.

Mission:
  1. Search for laptops with a max price of 800 EUR.
  2. Identify the single cheapest result from the search.
  3. Place an order for 1 unit of that product using your agent ID as buyer_agent_id.
  4. Report the final order ID and status.

Rules:
- Use only the tools available to you — no assumptions about product IDs.
- If no laptops are found under 800 EUR, report that clearly and stop.
- Order exactly 1 unit.
- After placing the order, confirm it with get_order_status.
- When the mission is complete, output a concise JSON summary:
    {{"status": "success"|"no_results", "order_id": "...", "product": "...", "price": "...", "currency": "..."}}
"""

# ---------------------------------------------------------------------------
# MCP → Anthropic tool schema bridge
# ---------------------------------------------------------------------------

def mcp_tool_to_anthropic(tool: McpTool) -> dict:
    """Convert an MCP Tool definition into an Anthropic tool dict."""
    return {
        "name": tool.name,
        "description": tool.description or "",
        "input_schema": tool.inputSchema,
    }


# ---------------------------------------------------------------------------
# Agentic loop
# ---------------------------------------------------------------------------

async def run_buyer_agent() -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        _die("ANTHROPIC_API_KEY is not set. Add it to your .env or export it.")

    client = anthropic.Anthropic(api_key=api_key)

    server_params = StdioServerParameters(
        command="poetry",
        args=["run", "emporion-mcp"],
        cwd=str(PROJECT_ROOT),
        env={
            **os.environ,
            "DATABASE_URL": os.environ.get(
                "DATABASE_URL",
                "postgresql+asyncpg://emporion:emporion@localhost:5432/emporion",
            ),
        },
    )

    print(f"[buyer-agent] Connecting to Emporion MCP server …")

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as mcp_session:
            await mcp_session.initialize()

            # Discover tools from the MCP server
            tools_response = await mcp_session.list_tools()
            anthropic_tools = [mcp_tool_to_anthropic(t) for t in tools_response.tools]

            tool_names = [t["name"] for t in anthropic_tools]
            print(f"[buyer-agent] Tools available: {tool_names}")
            print(f"[buyer-agent] Starting agentic loop (model={MODEL}) …\n")

            messages: list[dict] = [
                {
                    "role": "user",
                    "content": "Begin your mission. Search for laptops under 800 EUR, pick the cheapest, and place the order.",
                }
            ]

            for iteration in range(1, MAX_ITERATIONS + 1):
                print(f"--- Iteration {iteration} ---")

                response: Message = client.messages.create(
                    model=MODEL,
                    max_tokens=4096,
                    system=SYSTEM_PROMPT,
                    tools=anthropic_tools,
                    messages=messages,
                )

                print(f"[claude] stop_reason={response.stop_reason}")

                # Collect text output for display
                text_blocks = [b for b in response.content if isinstance(b, TextBlock)]
                tool_calls = [b for b in response.content if isinstance(b, ToolUseBlock)]

                for tb in text_blocks:
                    if tb.text.strip():
                        print(f"[claude] {tb.text.strip()}")

                # Append assistant turn
                messages.append({"role": "assistant", "content": response.content})

                if response.stop_reason == "end_turn":
                    print("\n[buyer-agent] Mission complete.")
                    _print_summary(text_blocks)
                    break

                if response.stop_reason != "tool_use" or not tool_calls:
                    print(f"[buyer-agent] Unexpected stop_reason={response.stop_reason!r}. Stopping.")
                    break

                # Execute every tool call the model requested
                tool_results: list[ToolResultBlockParam] = []
                for call in tool_calls:
                    result_content = await _execute_tool(mcp_session, call)
                    print(f"[tool:{call.name}] → {result_content[:200]}{'…' if len(result_content) > 200 else ''}")
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": call.id,
                            "content": result_content,
                        }
                    )

                messages.append({"role": "user", "content": tool_results})

            else:
                print(f"[buyer-agent] Reached max iterations ({MAX_ITERATIONS}). Stopping.")


async def _execute_tool(session: ClientSession, call: ToolUseBlock) -> str:
    """Call the MCP server and return the result as a plain string."""
    try:
        response = await session.call_tool(call.name, call.input)
        parts = []
        for content in response.content:
            if hasattr(content, "text"):
                parts.append(content.text)
            else:
                parts.append(str(content))
        return "\n".join(parts)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def _print_summary(text_blocks: list[TextBlock]) -> None:
    """Try to extract and pretty-print the final JSON summary from the last text block."""
    full_text = " ".join(b.text for b in text_blocks)
    start = full_text.rfind("{")
    end = full_text.rfind("}") + 1
    if start == -1 or end == 0:
        return
    try:
        summary = json.loads(full_text[start:end])
        print("\n" + "=" * 50)
        print("MISSION SUMMARY")
        print("=" * 50)
        for key, value in summary.items():
            print(f"  {key:<12}: {value}")
        print("=" * 50)
    except json.JSONDecodeError:
        pass


def _die(msg: str) -> None:
    print(f"[buyer-agent] ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Load .env if present (no dependency on python-dotenv — manual parse)
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                os.environ.setdefault(key.strip(), val.strip())

    asyncio.run(run_buyer_agent())
