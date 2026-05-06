"""Integration tests for MCP tool handlers — patches AsyncSessionLocal to use the test DB."""
import json
import uuid
from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from emporion.mcp import server as mcp_server
from emporion.models.product import Product


class TestSearchProductsTool:
    async def test_returns_matching_products(
        self, session: AsyncSession, product: Product
    ) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool("search_products", {"query": "Wireless"})
        data = json.loads(results[0].text)
        assert data["count"] == 1
        assert data["results"][0]["sku"] == "WHP-001"

    async def test_empty_result(self, session: AsyncSession, product: Product) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool("search_products", {"query": "xyz-no-match"})
        data = json.loads(results[0].text)
        assert data["count"] == 0

    async def test_with_price_filter(self, session: AsyncSession, product: Product) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool(
                "search_products",
                {"query": "Headphones", "filters": {"max_price": 100}},
            )
        data = json.loads(results[0].text)
        assert data["count"] == 0

    async def test_with_limit(self, session: AsyncSession, product: Product) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool(
                "search_products",
                {"query": "Headphones", "filters": {"limit": 1}},
            )
        data = json.loads(results[0].text)
        assert data["count"] == 1


class TestGetProductTool:
    async def test_found(self, session: AsyncSession, product: Product) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool("get_product", {"id": str(product.id)})
        data = json.loads(results[0].text)
        assert data["found"] is True
        assert data["product"]["name"] == "Wireless Headphones Pro"

    async def test_not_found(self, session: AsyncSession) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool("get_product", {"id": str(uuid.uuid4())})
        data = json.loads(results[0].text)
        assert data["found"] is False

    async def test_invalid_uuid(self, session: AsyncSession) -> None:
        with _patch_session(session):
            with pytest.raises(ValueError, match="valid UUID"):
                await mcp_server.call_tool("get_product", {"id": "not-a-uuid"})


class TestCreateOrderTool:
    async def test_creates_order(self, session: AsyncSession, product: Product) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool(
                "create_order",
                {
                    "product_id": str(product.id),
                    "quantity": 2,
                    "buyer_agent_id": "agent-test-001",
                },
            )
        data = json.loads(results[0].text)
        assert data["success"] is True
        assert data["order"]["status"] == "pending"
        assert data["order"]["quantity"] == 2
        assert data["order"]["total_price"] == "299.98"
        assert data["order"]["buyer_agent_id"] == "agent-test-001"

    async def test_product_not_found_returns_error(self, session: AsyncSession) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool(
                "create_order",
                {
                    "product_id": str(uuid.uuid4()),
                    "quantity": 1,
                    "buyer_agent_id": "agent-x",
                },
            )
        data = json.loads(results[0].text)
        assert "error" in data

    async def test_invalid_quantity_returns_error(
        self, session: AsyncSession, product: Product
    ) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool(
                "create_order",
                {
                    "product_id": str(product.id),
                    "quantity": 0,
                    "buyer_agent_id": "agent-x",
                },
            )
        data = json.loads(results[0].text)
        assert "error" in data


class TestGetOrderStatusTool:
    async def test_found(self, session: AsyncSession, product: Product) -> None:
        with _patch_session(session):
            create_result = await mcp_server.call_tool(
                "create_order",
                {"product_id": str(product.id), "quantity": 1, "buyer_agent_id": "agent-z"},
            )
        order_id = json.loads(create_result[0].text)["order"]["id"]

        with _patch_session(session):
            status_result = await mcp_server.call_tool(
                "get_order_status", {"order_id": order_id}
            )
        data = json.loads(status_result[0].text)
        assert data["found"] is True
        assert data["order"]["status"] == "pending"

    async def test_not_found(self, session: AsyncSession) -> None:
        with _patch_session(session):
            results = await mcp_server.call_tool(
                "get_order_status", {"order_id": str(uuid.uuid4())}
            )
        data = json.loads(results[0].text)
        assert data["found"] is False


# ---------------------------------------------------------------------------
# Helper — redirect AsyncSessionLocal to the test session
# ---------------------------------------------------------------------------

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator


def _patch_session(session: AsyncSession):
    @asynccontextmanager
    async def _fake_session() -> AsyncGenerator[AsyncSession, None]:
        yield session

    return patch("emporion.mcp.server.AsyncSessionLocal", _fake_session)
