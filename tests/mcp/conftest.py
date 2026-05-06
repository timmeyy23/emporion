import uuid
from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from emporion.db.base import Base
from emporion.models.order import Order, OrderStatus
from emporion.models.product import Category, Product

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture()
async def session() -> AsyncSession:
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        yield s
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture()
async def category(session: AsyncSession) -> Category:
    cat = Category(name="Electronics", slug="electronics")
    session.add(cat)
    await session.commit()
    await session.refresh(cat)
    return cat


@pytest_asyncio.fixture()
async def product(session: AsyncSession, category: Category) -> Product:
    p = Product(
        name="Wireless Headphones Pro",
        description="Noise-cancelling over-ear headphones",
        sku="WHP-001",
        price=Decimal("149.99"),
        currency="EUR",
        category_id=category.id,
    )
    session.add(p)
    await session.commit()
    await session.refresh(p)
    return p
