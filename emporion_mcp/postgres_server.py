"""Emporion MCP Server — direct PostgreSQL access, no HTTP intermediary."""
import asyncio
import dataclasses
import json
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from decimal import Decimal, InvalidOperation

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from emporion.db.base import AsyncSessionLocal
from emporion.mcp.repositories import OrderRepository, ProductRepository

# ---------------------------------------------------------------------------
# Tool schemas
# ---------------------------------------------------------------------------

TOOLS: list[Tool] = [
    Tool(
        name="search_products",
        description=(
            "Search the Emporion product catalogue. Supports full-text search across name, "
            "description, and SKU. Optional filters narrow results by category, price range, "
            "and currency."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Full-text search term (name, description, or SKU).",
                },
                "filters": {
                    "type": "object",
                    "description": "Optional filter object.",
                    "properties": {
                        "category": {
                            "type": "string",
                            "description": "Category name or slug (partial match).",
                        },
                        "min_price": {
                            "type": "number",
                            "description": "Minimum price (inclusive).",
                        },
                        "max_price": {
                            "type": "number",
                            "description": "Maximum price (inclusive).",
                        },
                        "currency": {
                            "type": "string",
                            "description": "ISO 4217 currency code, e.g. EUR, USD.",
                        },
                        "limit": {
                            "type": "integer",
                            "default": 20,
                            "minimum": 1,
                            "maximum": 100,
                        },
                        "offset": {
                            "type": "integer",
                            "default": 0,
                            "minimum": 0,
                        },
                    },
                    "additionalProperties": False,
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    ),
    Tool(
        name="get_product",
        description="Retrieve full details for a single product by its UUID.",
        inputSchema={
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "UUID of the product.",
                },
            },
            "required": ["id"],
            "additionalProperties": False,
        },
    ),
    Tool(
        name="create_order",
        description=(
            "Place a new order for a product. Returns the created order including its ID "
            "and initial status ('pending'). The price is locked at the current catalogue value."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "UUID of the product to order.",
                },
                "quantity": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of units to order.",
                },
                "buyer_agent_id": {
                    "type": "string",
                    "description": "Identifier of the agent or user placing the order.",
                },
            },
            "required": ["product_id", "quantity", "buyer_agent_id"],
            "additionalProperties": False,
        },
    ),
    Tool(
        name="get_order_status",
        description="Retrieve the current status and full details of an order by its UUID.",
        inputSchema={
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "UUID of the order.",
                },
            },
            "required": ["order_id"],
            "additionalProperties": False,
        },
    ),
]

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

app = Server("emporion")


@app.list_tools()
async def list_tools() -> list[Tool]:
    return TOOLS


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    async with AsyncSessionLocal() as session:
        match name:
            case "search_products":
                return await _search_products(session, arguments)
            case "get_product":
                return await _get_product(session, arguments)
            case "create_order":
                return await _create_order(session, arguments)
            case "get_order_status":
                return await _get_order_status(session, arguments)
            case _:
                raise ValueError(f"Unknown tool: {name!r}")


# ---------------------------------------------------------------------------
# Tool handlers
# ---------------------------------------------------------------------------

async def _search_products(session, args: dict) -> list[TextContent]:
    filters: dict = args.get("filters") or {}

    min_price = _parse_decimal(filters.get("min_price"))
    max_price = _parse_decimal(filters.get("max_price"))

    repo = ProductRepository(session)
    products = await repo.search(
        query=args["query"],
        category=filters.get("category"),
        min_price=min_price,
        max_price=max_price,
        currency=filters.get("currency"),
        limit=int(filters.get("limit", 20)),
        offset=int(filters.get("offset", 0)),
    )

    if not products:
        payload = {"results": [], "count": 0, "message": "No products matched the search criteria."}
    else:
        payload = {
            "results": [dataclasses.asdict(p) for p in products],
            "count": len(products),
        }

    return [TextContent(type="text", text=json.dumps(payload, indent=2))]


async def _get_product(session, args: dict) -> list[TextContent]:
    product_id = _parse_uuid(args["id"], "id")
    repo = ProductRepository(session)
    product = await repo.get_by_id(product_id)

    if product is None:
        payload = {"error": f"Product {args['id']} not found.", "found": False}
    else:
        payload = {"found": True, "product": dataclasses.asdict(product)}

    return [TextContent(type="text", text=json.dumps(payload, indent=2))]


async def _create_order(session, args: dict) -> list[TextContent]:
    product_id = _parse_uuid(args["product_id"], "product_id")
    quantity = int(args["quantity"])
    buyer_agent_id = str(args["buyer_agent_id"]).strip()

    if not buyer_agent_id:
        raise ValueError("buyer_agent_id must not be empty")

    repo = OrderRepository(session)
    try:
        order = await repo.create(
            product_id=product_id,
            quantity=quantity,
            buyer_agent_id=buyer_agent_id,
        )
    except ValueError as exc:
        return [TextContent(type="text", text=json.dumps({"error": str(exc)}, indent=2))]

    payload = {"success": True, "order": dataclasses.asdict(order)}
    return [TextContent(type="text", text=json.dumps(payload, indent=2))]


async def _get_order_status(session, args: dict) -> list[TextContent]:
    order_id = _parse_uuid(args["order_id"], "order_id")
    repo = OrderRepository(session)
    order = await repo.get_by_id(order_id)

    if order is None:
        payload = {"error": f"Order {args['order_id']} not found.", "found": False}
    else:
        payload = {"found": True, "order": dataclasses.asdict(order)}

    return [TextContent(type="text", text=json.dumps(payload, indent=2))]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_uuid(value: str, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError):
        raise ValueError(f"'{field}' is not a valid UUID: {value!r}")


def _parse_decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"Invalid decimal value: {value!r}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    asyncio.run(stdio_server(app))


if __name__ == "__main__":
    main()
