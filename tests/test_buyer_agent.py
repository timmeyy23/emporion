"""Unit tests for buyer_agent helpers — no real API or MCP calls."""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from anthropic.types import TextBlock, ToolUseBlock

from agents.buyer_agent import _execute_tool, _print_summary, mcp_tool_to_anthropic


class TestMcpToolToAnthropic:
    def test_converts_schema(self) -> None:
        tool = MagicMock()
        tool.name = "search_products"
        tool.description = "Search products"
        tool.inputSchema = {"type": "object", "properties": {"query": {"type": "string"}}}

        result = mcp_tool_to_anthropic(tool)

        assert result["name"] == "search_products"
        assert result["description"] == "Search products"
        assert result["input_schema"] == tool.inputSchema

    def test_none_description_becomes_empty_string(self) -> None:
        tool = MagicMock()
        tool.name = "get_product"
        tool.description = None
        tool.inputSchema = {}

        result = mcp_tool_to_anthropic(tool)
        assert result["description"] == ""


class TestExecuteTool:
    async def test_returns_text_from_mcp_response(self) -> None:
        content_item = MagicMock()
        content_item.text = '{"count": 1, "results": []}'

        mock_response = MagicMock()
        mock_response.content = [content_item]

        session = AsyncMock()
        session.call_tool = AsyncMock(return_value=mock_response)

        call = MagicMock(spec=ToolUseBlock)
        call.name = "search_products"
        call.input = {"query": "laptop"}

        result = await _execute_tool(session, call)
        assert "count" in result

    async def test_returns_error_json_on_exception(self) -> None:
        session = AsyncMock()
        session.call_tool = AsyncMock(side_effect=RuntimeError("connection refused"))

        call = MagicMock(spec=ToolUseBlock)
        call.name = "search_products"
        call.input = {"query": "laptop"}

        result = await _execute_tool(session, call)
        data = json.loads(result)
        assert "error" in data
        assert "connection refused" in data["error"]

    async def test_joins_multiple_content_items(self) -> None:
        item1, item2 = MagicMock(), MagicMock()
        item1.text = "part one"
        item2.text = "part two"

        mock_response = MagicMock()
        mock_response.content = [item1, item2]

        session = AsyncMock()
        session.call_tool = AsyncMock(return_value=mock_response)

        call = MagicMock(spec=ToolUseBlock)
        call.name = "get_product"
        call.input = {"id": "abc"}

        result = await _execute_tool(session, call)
        assert "part one" in result
        assert "part two" in result


class TestPrintSummary:
    def test_prints_valid_summary(self, capsys) -> None:
        blocks = [
            MagicMock(spec=TextBlock, text='Mission done. {"status": "success", "order_id": "abc-123", "product": "Laptop X", "price": "799.00", "currency": "EUR"}')
        ]
        _print_summary(blocks)
        captured = capsys.readouterr()
        assert "MISSION SUMMARY" in captured.out
        assert "abc-123" in captured.out

    def test_no_crash_on_empty_blocks(self, capsys) -> None:
        _print_summary([])
        captured = capsys.readouterr()
        assert captured.out == ""

    def test_no_crash_on_no_json(self, capsys) -> None:
        blocks = [MagicMock(spec=TextBlock, text="No JSON here at all.")]
        _print_summary(blocks)
        captured = capsys.readouterr()
        assert "MISSION SUMMARY" not in captured.out
