from collections.abc import Sequence
from typing import cast
from uuid import UUID, uuid4

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.warehouse import Warehouse


class WarehouseRepo:
    """Выполняет CRUD-операции со складами в транзакции переданной сессии."""

    def __init__(self, session: AsyncSession) -> None:
        """Создать репозиторий складов.

        Args:
            session: Сессия SQLAlchemy для выполнения запросов.
        """
        self.session = session

    async def create_warehouse(
        self,
        *,
        name: str,
        country: str,
        region: str,
        city: str,
        street: str,
        building: str,
        postal_code: str,
    ) -> Warehouse:
        """Создать активный склад с новым UUID.

        Args:
            name: Название склада.
            country: Страна.
            region: Регион.
            city: Город.
            street: Улица.
            building: Номер здания.
            postal_code: Почтовый индекс.

        Returns:
            Созданная модель склада с датами из базы данных.

        Raises:
            SQLAlchemyError: Не удалось вставить запись, в том числе при
                конфликте названия или адреса.
        """
        query = text("""
            INSERT INTO warehouses (
                id, name, country, region, city, street, building, postal_code,
                updated_at
            )
            VALUES (
                :warehouse_id, :name, :country, :region, :city, :street, :building,
                :postal_code, CURRENT_TIMESTAMP
            )
            RETURNING *
            """)
        params = {
            "warehouse_id": uuid4(),
            "name": name,
            "country": country,
            "region": region,
            "city": city,
            "street": street,
            "building": building,
            "postal_code": postal_code,
        }
        result = await self.session.scalars(
            select(Warehouse).from_statement(query), params
        )
        return cast(Warehouse, result.one())

    async def get_warehouse(self, warehouse_id: UUID) -> Warehouse | None:
        """Найти склад по идентификатору.

        Args:
            warehouse_id: UUID склада.

        Returns:
            Найденный склад или `None`, если запись отсутствует.

        Raises:
            SQLAlchemyError: Не удалось прочитать запись.
        """
        query = text("""
            SELECT *
            FROM warehouses
            WHERE id = :warehouse_id
            """)
        result = await self.session.scalars(
            select(Warehouse).from_statement(query), {"warehouse_id": warehouse_id}
        )
        return result.one_or_none()

    async def list_warehouses(
        self, *, active_only: bool = False
    ) -> Sequence[Warehouse]:
        """Получить склады в порядке возрастания идентификатора.

        Args:
            active_only: Ограничить выборку активными складами.

        Returns:
            Склады, подходящие под заданный фильтр.

        Raises:
            SQLAlchemyError: Не удалось прочитать записи.
        """
        query = text("""
            SELECT *
            FROM warehouses
            WHERE NOT :active_only OR is_active
            ORDER BY id
            """)
        result = await self.session.scalars(
            select(Warehouse).from_statement(query), {"active_only": active_only}
        )
        return result.all()

    async def update_warehouse(
        self,
        warehouse_id: UUID,
        *,
        name: str | None = None,
        country: str | None = None,
        region: str | None = None,
        city: str | None = None,
        street: str | None = None,
        building: str | None = None,
        postal_code: str | None = None,
    ) -> Warehouse | None:
        """Обновить переданные поля склада. Значение `None` пропускает поле.

        Args:
            warehouse_id: UUID склада.
            name: Новое название склада.
            country: Новая страна.
            region: Новый регион.
            city: Новый город.
            street: Новая улица.
            building: Новый номер здания.
            postal_code: Новый почтовый индекс.

        Returns:
            Обновлённый склад или `None`, если запись отсутствует.

        Raises:
            ValueError: Не передано ни одного поля для изменения.
            SQLAlchemyError: Не удалось обновить запись, в том числе при
                конфликте названия или адреса.
        """
        fields = {
            "name": name,
            "country": country,
            "region": region,
            "city": city,
            "street": street,
            "building": building,
            "postal_code": postal_code,
        }
        if all(value is None for value in fields.values()):
            raise ValueError("Укажите хотя бы одно поле для обновления склада")

        query = text("""
            UPDATE warehouses
            SET name = COALESCE(:name, name),
                country = COALESCE(:country, country),
                region = COALESCE(:region, region),
                city = COALESCE(:city, city),
                street = COALESCE(:street, street),
                building = COALESCE(:building, building),
                postal_code = COALESCE(:postal_code, postal_code),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :warehouse_id
            RETURNING *
            """)
        statement = select(Warehouse).from_statement(query)
        result = await self.session.scalars(
            statement,
            {"warehouse_id": warehouse_id, **fields},
            execution_options={"populate_existing": True},
        )
        return result.one_or_none()

    async def delete_warehouse(self, warehouse_id: UUID) -> bool:
        """Удалить запись о складе по идентификатору.

        Args:
            warehouse_id: UUID склада.

        Returns:
            `True`, если склад удалён, или `False`, если запись отсутствовала.

        Raises:
            SQLAlchemyError: Не удалось удалить склад, в том числе при наличии
                записей, ссылающихся на него по внешнему ключу.
        """
        query = text("""
            DELETE FROM warehouses
            WHERE id = :warehouse_id
            RETURNING id
            """)
        result = await self.session.execute(query, {"warehouse_id": warehouse_id})
        return result.scalar_one_or_none() is not None
