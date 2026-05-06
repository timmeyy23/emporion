"""Database access layer for the MCP server. All queries live here."""
import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from emporion.models.order import Order, OrderStatus
from emporion.models.product import Category, Product


# ---------------------------------------------------------------------------
# Value objects returned to the MCP layer (no SQLAlchemy objects leak out)
# ---------------------------------------------------------------------------

@dataclass
class ProductRow:
    id: str
    name: str
    description: str | None
    sku: str | None
    price: str
    currency: str
    category_name: str | None
    in_stock: bool


@dataclass
class OrderRow:
    id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: str
    total_price: str
    currency: str
    buyer_agent_id: str
    status: str
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Repositories
# ---------------------------------------------------------------------------

class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def search(
        self,
        query: str,
        *,
        category: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        currency: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ProductRow]:
        stmt = (
            select(Product)
            .options(selectinload(Product.category))
            .where(
                or_(
                    Product.name.ilike(f"%{query}%"),
                    Product.description.ilike(f"%{query}%"),
                    Product.sku.ilike(f"%{query}%"),
                )
            )
        )
        if category:
            stmt = stmt.join(Product.category).where(
                or_(Category.name.ilike(f"%{category}%"), Category.slug.ilike(f"%{category}%"))
            )
        if min_price is not None:
            stmt = stmt.where(Product.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.price <= max_price)
        if currency:
            stmt = stmt.where(Product.currency == currency.upper())

        stmt = stmt.order_by(Product.name).limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return [_to_product_row(p) for p in result.scalars().all()]

    async def get_by_id(self, product_id: uuid.UUID) -> ProductRow | None:
        stmt = (
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.id == product_id)
        )
        result = await self._session.execute(stmt)
        product = result.scalar_one_or_none()
        return _to_product_row(product) if product else None


class OrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        product_id: uuid.UUID,
        quantity: int,
        buyer_agent_id: str,
    ) -> OrderRow:
        # Load product to capture current price and verify existence
        product = await self._session.get(Product, product_id)
        if product is None:
            raise ValueError(f"Product {product_id} not found")
        if quantity < 1:
            raise ValueError("quantity must be >= 1")

        unit_price: Decimal = product.price
        total_price: Decimal = unit_price * quantity

        order = Order(
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            total_price=total_price,
            currency=product.currency,
            buyer_agent_id=buyer_agent_id,
            status=OrderStatus.pending,
        )
        self._session.add(order)
        await self._session.flush()  # populate order.id without committing
        await self._session.refresh(order)
        await self._session.commit()
        return _to_order_row(order, product.name)

    async def get_by_id(self, order_id: uuid.UUID) -> OrderRow | None:
        stmt = (
            select(Order)
            .options(selectinload(Order.product))
            .where(Order.id == order_id)
        )
        result = await self._session.execute(stmt)
        order = result.scalar_one_or_none()
        if order is None:
            return None
        return _to_order_row(order, order.product.name)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_product_row(p: Product) -> ProductRow:
    return ProductRow(
        id=str(p.id),
        name=p.name,
        description=p.description,
        sku=p.sku,
        price=str(p.price),
        currency=p.currency,
        category_name=p.category.name if p.category else None,
        in_stock=True,  # extend with inventory model when needed
    )


def _to_order_row(o: Order, product_name: str) -> OrderRow:
    return OrderRow(
        id=str(o.id),
        product_id=str(o.product_id),
        product_name=product_name,
        quantity=o.quantity,
        unit_price=str(o.unit_price),
        total_price=str(o.total_price),
        currency=o.currency,
        buyer_agent_id=o.buyer_agent_id,
        status=o.status.value,
        created_at=o.created_at.isoformat(),
        updated_at=o.updated_at.isoformat(),
    )
