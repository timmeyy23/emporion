"""SQLite Database Models as alternative to PostgreSQL."""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional
import uuid

DB_PATH = Path(__file__).parent / "emporion.db"


class SQLiteDB:
    """SQLite database wrapper for Emporion."""

    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Products table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    price_eur REAL NOT NULL,
                    stock INTEGER NOT NULL,
                    category TEXT,
                    specs TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Orders table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id TEXT PRIMARY KEY,
                    product_id TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    buyer_agent_id TEXT NOT NULL,
                    price_per_unit_eur REAL NOT NULL,
                    total_price_eur REAL NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(product_id) REFERENCES products(id)
                )
            """)

            conn.commit()

    def seed_products(self):
        """Seed database with sample products."""
        products = [
            ("prod-001", "MacBook Pro 16\"", "Professional laptop", 2499.00, 5, "Laptops", json.dumps({"processor": "Apple M3 Max", "ram_gb": 36, "storage_gb": 512})),
            ("prod-002", "Dell XPS 13", "Ultrabook", 1299.00, 12, "Laptops", json.dumps({"processor": "Intel Core i7-1360P", "ram_gb": 16, "storage_gb": 512})),
            ("prod-003", "ThinkPad X1 Carbon", "Business laptop", 1599.00, 8, "Laptops", json.dumps({"processor": "Intel Core i7-1365U", "ram_gb": 16, "storage_gb": 512})),
            ("prod-004", "LG UltraWide Monitor 34\"", "Ultra-wide display", 799.00, 15, "Monitors", json.dumps({"resolution": "3440x1440", "refresh_rate": "144Hz"})),
            ("prod-005", "Dell U2723DE Monitor 27\"", "Professional monitor", 449.00, 20, "Monitors", json.dumps({"resolution": "2560x1440", "refresh_rate": "60Hz"})),
            ("prod-006", "ASUS ProArt Monitor", "Color-accurate monitor", 899.00, 6, "Monitors", json.dumps({"resolution": "3840x2160", "color_accuracy": "Delta E < 2"})),
            ("prod-007", "Logitech MX Master 3S", "Wireless mouse", 99.00, 50, "Accessories", json.dumps({"dpi": "8000", "battery_life": "70 days"})),
            ("prod-008", "Keychron K8 Pro", "Mechanical keyboard", 199.00, 35, "Accessories", json.dumps({"switches": "Hot-swappable", "rgb": True})),
            ("prod-009", "Anker 737 Power Bank", "Portable charger", 159.00, 45, "Accessories", json.dumps({"capacity_wh": 277, "output_w": 140})),
            ("prod-010", "Belkin Thunderbolt 3 Hub", "USB hub", 349.00, 18, "Accessories", json.dumps({"ports": "TB3 x2, USB 3.1 x3, Ethernet"})),
        ]

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            for prod in products:
                cursor.execute("""
                    INSERT OR IGNORE INTO products
                    (id, name, description, price_eur, stock, category, specs)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, prod)
            conn.commit()

    def search_products(self, query: str, limit: int = 20) -> list[dict]:
        """Search products by name or description."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM products
                WHERE name LIKE ? OR description LIKE ? OR category LIKE ?
                LIMIT ?
            """, (f"%{query}%", f"%{query}%", f"%{query}%", limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_product(self, product_id: str) -> Optional[dict]:
        """Get product by ID."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def create_order(self, product_id: str, quantity: int, buyer_agent_id: str) -> dict:
        """Create a new order."""
        product = self.get_product(product_id)
        if not product:
            raise ValueError(f"Product {product_id} not found")

        if quantity > product["stock"]:
            raise ValueError(f"Insufficient stock. Available: {product['stock']}, Requested: {quantity}")

        order_id = str(uuid.uuid4())
        total_price = product["price_eur"] * quantity

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Create order
            cursor.execute("""
                INSERT INTO orders
                (id, product_id, quantity, buyer_agent_id, price_per_unit_eur, total_price_eur, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (order_id, product_id, quantity, buyer_agent_id, product["price_eur"], total_price, "pending"))

            # Update stock
            cursor.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (quantity, product_id)
            )

            conn.commit()

        return {
            "id": order_id,
            "product_id": product_id,
            "quantity": quantity,
            "buyer_agent_id": buyer_agent_id,
            "price_per_unit_eur": product["price_eur"],
            "total_price_eur": total_price,
            "status": "pending",
            "created_at": datetime.now().isoformat()
        }

    def get_order(self, order_id: str) -> Optional[dict]:
        """Get order by ID."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
            row = cursor.fetchone()
            return dict(row) if row else None


# Singleton instance
_db = None


def get_db() -> SQLiteDB:
    """Get database instance."""
    global _db
    if _db is None:
        _db = SQLiteDB()
        _db.seed_products()
    return _db
