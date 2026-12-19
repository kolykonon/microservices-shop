import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.db import get_session
from app.main import app
from app.models.stock_item import StockItem


@pytest.fixture
async def postgres_sessions() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Подготовить таблицы моделей в отдельной схеме PostgreSQL для теста.

    Yields:
        Фабрика сессий с доступом к временной схеме теста.
    """
    postgres_url = os.environ.get("INVENTORY_TEST_POSTGRES_URL")
    if not postgres_url:
        pytest.skip("Укажите INVENTORY_TEST_POSTGRES_URL для тестов PostgreSQL")

    schema = f"inventory_test_{uuid4().hex}"
    engine = create_async_engine(
        postgres_url, connect_args={"server_settings": {"search_path": schema}}
    )
    try:
        async with engine.begin() as connection:
            await connection.execute(CreateSchema(schema))
            await connection.run_sync(StockItem.metadata.create_all)

        try:
            yield async_sessionmaker(engine, expire_on_commit=False)
        finally:
            async with engine.begin() as connection:
                await connection.execute(DropSchema(schema, cascade=True))
    finally:
        await engine.dispose()


@pytest.fixture
async def client(
    postgres_sessions: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    """Подключить приложение к тестовой схеме PostgreSQL.

    Args:
        postgres_sessions: Фабрика сессий для временной схемы теста.

    Yields:
        Клиент для запросов к приложению через ASGI.
    """

    async def get_test_session() -> AsyncIterator[AsyncSession]:
        """Открыть сессию в тестовой схеме на время запроса.

        Yields:
            Асинхронная сессия запроса.
        """
        async with postgres_sessions() as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as test_client:
            yield test_client
    finally:
        del app.dependency_overrides[get_session]
