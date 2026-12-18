from collections.abc import Sequence
from uuid import UUID

from fastapi import APIRouter, Response, status

from app.api.deps import WarehouseServiceDep
from app.models.warehouse import Warehouse
from app.schemas.warehouse import WarehouseCreate, WarehouseRead, WarehouseUpdate

router = APIRouter(prefix="/warehouses", tags=["Склады"])


@router.post("", response_model=WarehouseRead, status_code=status.HTTP_201_CREATED)
async def create_warehouse(
    data: WarehouseCreate, service: WarehouseServiceDep
) -> Warehouse:
    """Создать активный склад.

    Args:
        data: Название и адрес нового склада.
        service: Сервис управления складами.

    Returns:
        Созданный склад.
    """
    return await service.create_warehouse(data)


@router.get("", response_model=list[WarehouseRead])
async def list_warehouses(
    service: WarehouseServiceDep, active_only: bool = False
) -> Sequence[Warehouse]:
    """Получить список складов.

    Args:
        service: Сервис управления складами.
        active_only: Вернуть только активные склады.

    Returns:
        Склады, подходящие под заданный фильтр.
    """
    return await service.list_warehouses(active_only=active_only)


@router.get("/{warehouse_id}", response_model=WarehouseRead)
async def get_warehouse(warehouse_id: UUID, service: WarehouseServiceDep) -> Warehouse:
    """Получить склад по идентификатору.

    Args:
        warehouse_id: UUID склада.
        service: Сервис управления складами.

    Returns:
        Найденный склад.
    """
    return await service.get_warehouse(warehouse_id)


@router.patch("/{warehouse_id}", response_model=WarehouseRead)
async def update_warehouse(
    warehouse_id: UUID, data: WarehouseUpdate, service: WarehouseServiceDep
) -> Warehouse:
    """Частично обновить название или адрес склада.

    Args:
        warehouse_id: UUID склада.
        data: Новые значения полей склада.
        service: Сервис управления складами.

    Returns:
        Склад с сохранёнными изменениями.
    """
    return await service.update_warehouse(warehouse_id, data)


@router.delete(
    "/{warehouse_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response
)
async def delete_warehouse(warehouse_id: UUID, service: WarehouseServiceDep) -> None:
    """Удалить склад.

    Args:
        warehouse_id: UUID удаляемого склада.
        service: Сервис управления складами.
    """
    await service.delete_warehouse(warehouse_id)
