from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.stock_item import StockItem
from app.models.warehouse import Warehouse
from app.schemas.warehouse import WarehouseRead

WAREHOUSES_URL = "/api/v1/warehouses"


async def test_health(client: AsyncClient) -> None:
    """Проверить успешный ответ служебного эндпоинта.

    Args:
        client: Клиент приложения с тестовой БД.
    """
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("url", "location"),
    [
        (f"{WAREHOUSES_URL}/invalid-uuid", ["path", "warehouse_id"]),
        (f"{WAREHOUSES_URL}?active_only=invalid", ["query", "active_only"]),
    ],
)
async def test_warehouse_invalid_parameters_return_validation_error(
    client: AsyncClient, url: str, location: list[str]
) -> None:
    """Проверить валидацию UUID и булевого фильтра на уровне HTTP.

    Args:
        client: Клиент приложения с тестовой БД.
        url: Путь запроса с недопустимым параметром.
        location: Ожидаемое расположение ошибки в ответе FastAPI.
    """
    response = await client.get(url)

    assert response.status_code == 422
    [detail] = response.json()["detail"]
    assert detail["loc"] == location


async def test_warehouse_lifecycle(
    client: AsyncClient, warehouse_payload: dict[str, str]
) -> None:
    """Проверить создание, чтение, частичное обновление и удаление склада.

    Args:
        client: Клиент приложения с тестовой БД.
        warehouse_payload: Валидное название и адрес склада.
    """
    response = await client.post(WAREHOUSES_URL, json=warehouse_payload)
    assert response.status_code == 201
    created = WarehouseRead.model_validate(response.json())
    assert created.model_dump(include=set(warehouse_payload)) == warehouse_payload
    assert created.is_active is True
    assert created.created_at.utcoffset() is not None
    assert created.updated_at.utcoffset() is not None

    warehouse_url = f"{WAREHOUSES_URL}/{created.id}"
    response = await client.get(warehouse_url)
    assert response.status_code == 200
    assert WarehouseRead.model_validate(response.json()) == created

    response = await client.patch(
        warehouse_url, json={"name": "Переименованный склад", "city": None}
    )
    assert response.status_code == 200
    updated = WarehouseRead.model_validate(response.json())
    assert updated.model_dump(exclude={"updated_at"}) == created.model_copy(
        update={"name": "Переименованный склад"}
    ).model_dump(exclude={"updated_at"})
    assert updated.updated_at >= created.updated_at

    response = await client.get(warehouse_url)
    assert response.status_code == 200
    assert WarehouseRead.model_validate(response.json()) == updated

    response = await client.delete(warehouse_url)
    assert response.status_code == 204
    assert response.content == b""
    assert (await client.get(warehouse_url)).status_code == 404


async def test_warehouse_list_filters_inactive_and_orders_by_id(
    client: AsyncClient,
    postgres_sessions: async_sessionmaker[AsyncSession],
    warehouse_payload: dict[str, str],
) -> None:
    """Проверить сортировку списка и фильтрацию неактивных складов.

    Args:
        client: Клиент приложения с тестовой БД.
        postgres_sessions: Фабрика сессий для подготовки неактивного склада.
        warehouse_payload: Исходное название и адрес склада.
    """
    response = await client.get(WAREHOUSES_URL)
    assert response.status_code == 200
    assert response.json() == []

    inactive_id = UUID(int=2)
    active_id = UUID(int=1)
    async with postgres_sessions.begin() as session:
        session.add(Warehouse(id=inactive_id, is_active=False, **warehouse_payload))
        await session.flush()
        active_payload = {
            **warehouse_payload,
            "name": "Резервный склад",
            "building": "22",
        }
        session.add(Warehouse(id=active_id, **active_payload))

    response = await client.get(WAREHOUSES_URL)
    assert response.status_code == 200
    listed = [WarehouseRead.model_validate(item) for item in response.json()]
    assert [(warehouse.id, warehouse.is_active) for warehouse in listed] == [
        (active_id, True),
        (inactive_id, False),
    ]

    response = await client.get(WAREHOUSES_URL, params={"active_only": "true"})
    assert response.status_code == 200
    [active] = response.json()
    assert UUID(active["id"]) == active_id


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
async def test_missing_warehouse_returns_not_found(
    client: AsyncClient, method: str
) -> None:
    """Проверить ответ 404 для существующего формата UUID без записи в БД.

    Args:
        client: Клиент приложения с тестовой БД.
        method: HTTP-метод для обращения к отсутствующему складу.
    """
    warehouse_id = uuid4()
    response = await client.request(
        method,
        f"{WAREHOUSES_URL}/{warehouse_id}",
        json={"name": "Резервный склад"} if method == "PATCH" else None,
    )

    assert response.status_code == 404
    assert response.json() == {"detail": f"Склад {warehouse_id} не найден"}


@pytest.mark.parametrize("changes", [{}, {"name": None}])
async def test_empty_warehouse_update_returns_validation_error(
    client: AsyncClient, changes: dict[str, None]
) -> None:
    """Проверить формат HTTP-ошибки для PATCH без новых значений.

    Args:
        client: Клиент приложения с тестовой БД.
        changes: Пустой объект или объект с единственным полем `null`.
    """
    response = await client.patch(f"{WAREHOUSES_URL}/{uuid4()}", json=changes)

    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {
                "loc": ["body"],
                "msg": "Укажите хотя бы одно поле для обновления склада",
                "type": "value_error",
            }
        ]
    }


@pytest.mark.parametrize(
    ("differences", "detail"),
    [
        ({"building": "99"}, "Склад с таким названием уже существует"),
        (
            {"name": "Резервный склад", "postal_code": "141401"},
            "Склад по этому адресу уже существует",
        ),
    ],
    ids=["duplicate-name", "duplicate-address"],
)
@pytest.mark.parametrize("method", ["POST", "PATCH"])
async def test_warehouse_conflicts_return_specific_error(
    client: AsyncClient,
    warehouse_payload: dict[str, str],
    differences: dict[str, str],
    detail: str,
    method: str,
) -> None:
    """Проверить ошибки уникальности названия и адреса при записи склада.

    Args:
        client: Клиент приложения с тестовой БД.
        warehouse_payload: Данные склада, который занимает название и адрес.
        differences: Поля, которые отличаются в конфликтующем наборе данных.
        detail: Ожидаемое сообщение о нарушении уникальности.
        method: HTTP-метод конфликтующей операции.
    """
    response = await client.post(WAREHOUSES_URL, json=warehouse_payload)
    assert response.status_code == 201

    conflict = warehouse_payload | differences
    if method == "POST":
        response = await client.post(WAREHOUSES_URL, json=conflict)
    else:
        original = {**warehouse_payload, "name": "Южный склад", "building": "77"}
        response = await client.post(WAREHOUSES_URL, json=original)
        assert response.status_code == 201
        before_update = response.json()
        warehouse_url = f"{WAREHOUSES_URL}/{before_update['id']}"
        response = await client.patch(warehouse_url, json=conflict)
        persisted = await client.get(warehouse_url)
        assert persisted.status_code == 200
        assert persisted.json() == before_update

    assert response.status_code == 409
    assert response.json() == {"detail": detail}


async def test_warehouse_with_stock_cannot_be_deleted(
    client: AsyncClient,
    postgres_sessions: async_sessionmaker[AsyncSession],
    warehouse_payload: dict[str, str],
) -> None:
    """Проверить преобразование нарушения внешнего ключа в HTTP 409.

    Args:
        client: Клиент приложения с тестовой БД.
        postgres_sessions: Фабрика сессий для записи складского остатка.
        warehouse_payload: Валидное название и адрес склада.
    """
    response = await client.post(WAREHOUSES_URL, json=warehouse_payload)
    assert response.status_code == 201
    warehouse_id = UUID(response.json()["id"])
    async with postgres_sessions.begin() as session:
        session.add(StockItem(id=uuid4(), warehouse_id=warehouse_id, sku_id=101))

    warehouse_url = f"{WAREHOUSES_URL}/{warehouse_id}"
    response = await client.delete(warehouse_url)

    assert response.status_code == 409
    assert response.json() == {"detail": "У склада есть связанные записи"}
    assert (await client.get(warehouse_url)).status_code == 200
