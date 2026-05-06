import uuid
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from emporion.mcp.repositories import OrderRepository, ProductRepository
from emporion.models.product import Category, Product


class TestProductRepository:
    async def test_search_by_name(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        results = await repo.search("Wireless")
        assert len(results) == 1
        assert results[0].name == "Wireless Headphones Pro"

    async def test_search_case_insensitive(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        results = await repo.search("wireless")
        assert len(results) == 1

    async def test_search_by_sku(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        results = await repo.search("WHP-001")
        assert len(results) == 1

    async def test_search_no_match(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        results = await repo.search("zzznomatch")
        assert results == []

    async def test_search_filter_min_price(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        results = await repo.search("Headphones", min_price=Decimal("200"))
        assert results == []

        results = await repo.search("Headphones", min_price=Decimal("100"))
        assert len(results) == 1

    async def test_search_filter_max_price(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        results = await repo.search("Headphones", max_price=Decimal("100"))
        assert results == []

        results = await repo.search("Headphones", max_price=Decimal("200"))
        assert len(results) == 1

    async def test_search_filter_currency(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        assert await repo.search("Headphones", currency="USD") == []
        assert len(await repo.search("Headphones", currency="EUR")) == 1

    async def test_get_by_id_found(self, session: AsyncSession, product: Product) -> None:
        repo = ProductRepository(session)
        row = await repo.get_by_id(product.id)
        assert row is not None
        assert row.id == str(product.id)
        assert row.sku == "WHP-001"
        assert row.price == "149.99"
        assert row.category_name == "Electronics"

    async def test_get_by_id_not_found(self, session: AsyncSession) -> None:
        repo = ProductRepository(session)
        row = await repo.get_by_id(uuid.uuid4())
        assert row is None


class TestOrderRepository:
    async def test_create_order(self, session: AsyncSession, product: Product) -> None:
        repo = OrderRepository(session)
        order = await repo.create(
            product_id=product.id,
            quantity=3,
            buyer_agent_id="agent-claude-001",
        )
        assert order.quantity == 3
        assert order.unit_price == "149.99"
        assert order.total_price == "449.97"
        assert order.currency == "EUR"
        assert order.buyer_agent_id == "agent-claude-001"
        assert order.status == "pending"
        assert order.product_name == "Wireless Headphones Pro"

    async def test_create_order_invalid_product(self, session: AsyncSession) -> None:
        repo = OrderRepository(session)
        with pytest.raises(ValueError, match="not found"):
            await repo.create(
                product_id=uuid.uuid4(),
                quantity=1,
                buyer_agent_id="agent-x",
            )

    async def test_create_order_invalid_quantity(
        self, session: AsyncSession, product: Product
    ) -> None:
        repo = OrderRepository(session)
        with pytest.raises(ValueError, match="quantity"):
            await repo.create(product_id=product.id, quantity=0, buyer_agent_id="agent-x")

    async def test_get_order_by_id(self, session: AsyncSession, product: Product) -> None:
        repo = OrderRepository(session)
        created = await repo.create(product_id=product.id, quantity=1, buyer_agent_id="agent-y")
        fetched = await repo.get_by_id(uuid.UUID(created.id))
        assert fetched is not None
        assert fetched.id == created.id
        assert fetched.status == "pending"

    async def test_get_order_not_found(self, session: AsyncSession) -> None:
        repo = OrderRepository(session)
        assert await repo.get_by_id(uuid.uuid4()) is None
