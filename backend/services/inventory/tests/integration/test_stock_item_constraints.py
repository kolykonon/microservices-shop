from uuid import UUID, uuid4

import pytest
from asyncpg.exceptions import CheckViolationError, UniqueViolationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.stock_item import StockItem
from app.models.warehouse import Warehouse


@pytest.fixture
async def warehouse_id(
    postgres_sessions: async_sessionmaker[AsyncSession],
    warehouse_payload: dict[str, str],
) -> UUID:
    """Создать склад для проверки ограничений остатков.

    Args:
        postgres_sessions: Фабрика сессий для временной схемы теста.
        warehouse_payload: Валидное название и адрес склада.

    Returns:
        Идентификатор сохранённого склада.
    """
    warehouse = Warehouse(id=uuid4(), **warehouse_payload)
    async with postgres_sessions.begin() as session:
        session.add(warehouse)
    return warehouse.id


async def test_stock_item_defaults_to_zero(
    postgres_sessions: async_sessionmaker[AsyncSession], warehouse_id: UUID
) -> None:
    """Проверить нулевые значения остатков и версии для новой записи.

    Args:
        postgres_sessions: Фабрика сессий для временной схемы теста.
        warehouse_id: Идентификатор склада для нового остатка.
    """
    stock_item_id = uuid4()
    async with postgres_sessions.begin() as session:
        session.add(StockItem(id=stock_item_id, warehouse_id=warehouse_id, sku_id=101))

    async with postgres_sessions() as session:
        stock_item = await session.get(StockItem, stock_item_id)

    assert stock_item is not None
    assert stock_item.quantity == 0
    assert stock_item.reserved_quantity == 0
    assert stock_item.stock_version == 0


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"quantity": -1}, "ck_stock_items_quantity_nonnegative"),
        ({"reserved_quantity": -1}, "ck_stock_items_reserved_quantity_valid"),
        ({"reserved_quantity": 2}, "ck_stock_items_reserved_quantity_valid"),
        ({"stock_version": -1}, "ck_stock_items_stock_version_nonnegative"),
    ],
    ids=[
        "negative-quantity",
        "negative-reserve",
        "reserve-exceeds-quantity",
        "negative-version",
    ],
)
async def test_stock_item_rejects_invalid_values(
    postgres_sessions: async_sessionmaker[AsyncSession],
    warehouse_id: UUID,
    values: dict[str, int],
    constraint: str,
) -> None:
    """Проверить ограничения PostgreSQL на количества и версию остатка.

    Args:
        postgres_sessions: Фабрика сессий для временной схемы теста.
        warehouse_id: Идентификатор склада для нового остатка.
        values: Недопустимые значения для записи остатка.
        constraint: Имя ограничения PostgreSQL, которое должно сработать.
    """
    fields = {"quantity": 1, **values}
    with pytest.raises(IntegrityError) as error:
        async with postgres_sessions.begin() as session:
            session.add(
                StockItem(id=uuid4(), warehouse_id=warehouse_id, sku_id=101, **fields)
            )

    violation = error.value.driver_exception
    assert isinstance(violation, CheckViolationError)
    assert getattr(violation, "constraint_name", None) == constraint


async def test_stock_item_is_unique_per_warehouse_and_sku(
    postgres_sessions: async_sessionmaker[AsyncSession], warehouse_id: UUID
) -> None:
    """Проверить запрет повторной записи для пары склада и SKU.

    Args:
        postgres_sessions: Фабрика сессий для временной схемы теста.
        warehouse_id: Идентификатор склада, на котором повторяется SKU.
    """
    async with postgres_sessions.begin() as session:
        session.add(StockItem(id=uuid4(), warehouse_id=warehouse_id, sku_id=101))

    with pytest.raises(IntegrityError) as error:
        async with postgres_sessions.begin() as session:
            session.add(StockItem(id=uuid4(), warehouse_id=warehouse_id, sku_id=101))

    violation = error.value.driver_exception
    assert isinstance(violation, UniqueViolationError)
    assert getattr(violation, "constraint_name", None) == "uq_stock_items_warehouse_sku"
