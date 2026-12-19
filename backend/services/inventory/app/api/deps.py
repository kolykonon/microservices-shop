from typing import Annotated

from fastapi import Depends

from app.core.db import SessionDep
from app.repositories.warehouse_repo import WarehouseRepo
from app.services.warehouse_service import WarehouseService


async def get_warehouse_service(session: SessionDep) -> WarehouseService:
    """Создать сервис складов для текущего запроса.

    Args:
        session: Сессия базы данных текущего запроса.

    Returns:
        Сервис складов с репозиторием, использующим переданную сессию.
    """
    return WarehouseService(WarehouseRepo(session))


WarehouseServiceDep = Annotated[WarehouseService, Depends(get_warehouse_service)]
