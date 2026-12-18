from fastapi import APIRouter

from app.api.deps import WarehouseServiceDep
from app.schemas.warehouse import WarehouseCreate, WarehouseRead

router = APIRouter(prefix="/warehouse", tags=["warehouses"])


@router.post("/", response_model=WarehouseRead)
async def create_warehouse(data: WarehouseCreate, service: WarehouseServiceDep):
    return await service.create_warehouse(data)
