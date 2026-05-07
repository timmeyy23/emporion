"""Emporion MCP Server — FastMCP with In-Memory/SQLite Backend."""
from mcp.server import FastMCP
from typing import Any, Optional
from datetime import datetime
import json

# Initialize FastMCP server
server = FastMCP("emporion-standalone")

# Hardcoded product database
PRODUCTS = [
    {
        "id": 1,
        "name": "MacBook Pro 16\"",
        "price_eur": 2499.00,
        "stock": 5,
        "specs": {
            "processor": "Apple M3 Max",
            "ram_gb": 36,
            "storage_gb": 512,
            "display": "16-inch Liquid Retina XDR",
            "category": "Laptops"
        }
    },
    {
        "id": 2,
        "name": "Dell XPS 13",
        "price_eur": 1299.00,
        "stock": 12,
        "specs": {
            "processor": "Intel Core i7-1360P",
            "ram_gb": 16,
            "storage_gb": 512,
            "display": "13.3-inch OLED",
            "category": "Laptops"
        }
    },
    {
        "id": 3,
        "name": "ThinkPad X1 Carbon",
        "price_eur": 1599.00,
        "stock": 8,
        "specs": {
            "processor": "Intel Core i7-1365U",
            "ram_gb": 16,
            "storage_gb": 512,
            "display": "14-inch IPS",
            "category": "Laptops"
        }
    },
    {
        "id": 4,
        "name": "LG UltraWide Monitor 34\"",
        "price_eur": 799.00,
        "stock": 15,
        "specs": {
            "resolution": "3440x1440",
            "refresh_rate": "144Hz",
            "panel_type": "IPS",
            "inputs": "DisplayPort, HDMI, USB-C",
            "category": "Monitors"
        }
    },
    {
        "id": 5,
        "name": "Dell U2723DE Monitor 27\"",
        "price_eur": 449.00,
        "stock": 20,
        "specs": {
            "resolution": "2560x1440",
            "refresh_rate": "60Hz",
            "panel_type": "IPS",
            "inputs": "DisplayPort, HDMI, USB-C",
            "category": "Monitors"
        }
    },
    {
        "id": 6,
        "name": "ASUS ProArt PA328QV Monitor",
        "price_eur": 899.00,
        "stock": 6,
        "specs": {
            "resolution": "3840x2160",
            "refresh_rate": "60Hz",
            "panel_type": "IPS",
            "color_accuracy": "Delta E < 2",
            "category": "Monitors"
        }
    },
    {
        "id": 7,
        "name": "Logitech MX Master 3S Mouse",
        "price_eur": 99.00,
        "stock": 50,
        "specs": {
            "connectivity": "Wireless 2.4GHz + Bluetooth",
            "dpi": "8000",
            "battery_life": "70 days",
            "buttons": "8",
            "category": "Accessories"
        }
    },
    {
        "id": 8,
        "name": "Keychron K8 Pro Keyboard",
        "price_eur": 199.00,
        "stock": 35,
        "specs": {
            "layout": "TKL",
            "switches": "Mechanical (hot-swappable)",
            "connectivity": "Wireless + USB-C",
            "rgb_backlight": True,
            "category": "Accessories"
        }
    },
    {
        "id": 9,
        "name": "Anker 737 Power Bank 140W",
        "price_eur": 159.00,
        "stock": 45,
        "specs": {
            "capacity_wh": 277,
            "output_watts": 140,
            "ports": "3x USB-C, 1x USB-A",
            "weight_g": 1045,
            "category": "Accessories"
        }
    },
    {
        "id": 10,
        "name": "Belkin Thunderbolt 3 Hub",
        "price_eur": 349.00,
        "stock": 18,
        "specs": {
            "ports": "2x Thunderbolt 3, 3x USB 3.1, Ethernet, HDMI",
            "max_power_delivery_w": 96,
            "data_transfer_gbps": 40,
            "daisy_chain": True,
            "category": "Accessories"
        }
    }
]

# In-memory order storage
ORDERS = {}
ORDER_COUNTER = 0


@server.tool()
def search_products(query: str) -> list[dict[str, Any]]:
    """Search for products by name or specs.

    Args:
        query: Search term to match against product names and specifications

    Returns:
        List of matching products with all details
    """
    query_lower = query.lower()
    results = []

    for product in PRODUCTS:
        # Search in product name
        if query_lower in product["name"].lower():
            results.append(product)
        # Search in specs
        else:
            specs_str = str(product["specs"]).lower()
            if query_lower in specs_str:
                results.append(product)

    return results


@server.tool()
def get_product(product_id: int) -> Optional[dict[str, Any]]:
    """Get a single product by its ID.

    Args:
        product_id: The unique identifier of the product

    Returns:
        Product details if found, None otherwise
    """
    for product in PRODUCTS:
        if product["id"] == product_id:
            return product
    return None


@server.tool()
def create_order(product_id: int, quantity: int, buyer_agent_id: str) -> dict[str, Any]:
    """Create a new order for a product.

    Args:
        product_id: The ID of the product to order
        quantity: How many units to order
        buyer_agent_id: The ID of the buyer agent placing the order

    Returns:
        Order details including order ID, total price, and timestamp

    Raises:
        ValueError: If product not found or insufficient stock
    """
    global ORDER_COUNTER

    # Validate product exists
    product = get_product(product_id)
    if not product:
        raise ValueError(f"Product with ID {product_id} not found")

    # Validate stock
    if quantity > product["stock"]:
        raise ValueError(
            f"Insufficient stock for product '{product['name']}'. "
            f"Available: {product['stock']}, Requested: {quantity}"
        )

    if quantity <= 0:
        raise ValueError("Quantity must be greater than 0")

    # Create order
    ORDER_COUNTER += 1
    order_id = f"ORD-{ORDER_COUNTER:06d}"

    total_price = product["price_eur"] * quantity

    order = {
        "order_id": order_id,
        "product_id": product_id,
        "product_name": product["name"],
        "quantity": quantity,
        "price_per_unit_eur": product["price_eur"],
        "total_price_eur": round(total_price, 2),
        "buyer_agent_id": buyer_agent_id,
        "status": "created",
        "created_at": datetime.now().isoformat()
    }

    # Store order in memory
    ORDERS[order_id] = order

    # Update product stock
    product["stock"] -= quantity

    return order


if __name__ == "__main__":
    server.run()
