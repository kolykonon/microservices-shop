from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.warehouse import Warehouse
from app.schemas.warehouse import WarehouseCreate, WarehouseUpdate


class WarehouseRepo:
    """Repository for working with warehouses table."""

    def __init__(self, session: AsyncSession, model: type[Warehouse]) -> None:
        self.session = session
        self.model = model

    async def create_warehouse(self, data: WarehouseCreate) -> Warehouse:
        """Method for creating new warehouse in database.

        Params:
            data: pydantic schema for creating warehouse.

        """
        stmt = text("""
            INSERT INTO warehouses (name, adress)
            VALUES (:name, :adress)
            """)  # raw sql is used only for educational purposes
        result = await self.session.execute(
            stmt,
            params={"name": data.name, "adress": data.adress},
        )
        await self.session.commit()
        return result.scalar_one()

    async def get_warehouse(self, warehouse_id: int) -> Warehouse:
        """
        Method for getting warehouse by warehouse_id.
        :param warehouse_id:
        :return:
        """
        stmt = text("""
            SELECT * FROM warehouses WHERE id = :warehouse_id
            """)
        result = await self.session.execute(stmt, params={"warehouse_id": warehouse_id})
        return result.scalar_one()

    async def update_warehouse(
        self, warehouse_id: int, data: WarehouseUpdate
    ) -> Warehouse:
        """
        Method for updating warehouse in database.
        :param warehouse_id: id of warehouse.
        :param data: data to update warehouse.
        :return: warehouse with updated data.
        """
        stmt = text("""
        UPDATE warehouses
        SET name = :name, adress = :adress
        WHERE id = :warehouse_id""")
        result = await self.session.execute(
            stmt,
            params={
                "warehouse_id": warehouse_id,
                "name": data.name,
                "adress": data.address,
            },
        )
        await self.session.commit()
        await self.session.flush()
        return result.scalar_one()

    async def delete_warehouse(self, warehouse_id: int) -> None:
        """
        Method for deleting warehouse in database.
        :param warehouse_id: warehouse id.
        :return: None
        """
