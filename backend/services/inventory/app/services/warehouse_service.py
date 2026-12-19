from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager
from uuid import UUID

from asyncpg.exceptions import ForeignKeyViolationError, UniqueViolationError
from sqlalchemy.exc import IntegrityError

from app.models.warehouse import Warehouse
from app.repositories.warehouse_repo import WarehouseRepo
from app.schemas.warehouse import WarehouseCreate, WarehouseUpdate
from app.services.errors import (
    WarehouseAddressAlreadyExists,
    WarehouseHasDependencies,
    WarehouseNameAlreadyExists,
    WarehouseNotFound,
    WarehouseUpdateEmpty,
)


class WarehouseService:
    """Управляет созданием, чтением, обновлением и удалением складов."""

    def __init__(self, repo: WarehouseRepo) -> None:
        """Создать сервис управления складами.

        Args:
            repo: Репозиторий складов с сессией для текущего запроса.
        """
        self.repo = repo

    async def create_warehouse(self, data: WarehouseCreate) -> Warehouse:
        """Создать активный склад.

        Args:
            data: Название и адрес нового склада.

        Returns:
            Сохранённый склад с присвоенным идентификатором.

        Raises:
            WarehouseNameAlreadyExists: Название склада уже занято.
            WarehouseAddressAlreadyExists: По этому адресу уже есть склад.
        """
        async with self._transaction():
            return await self.repo.create_warehouse(**data.model_dump())

    async def get_warehouse(self, warehouse_id: UUID) -> Warehouse:
        """Получить склад по идентификатору.

        Args:
            warehouse_id: UUID склада.

        Returns:
            Найденный склад.

        Raises:
            WarehouseNotFound: Склад с таким идентификатором отсутствует.
        """
        warehouse = await self.repo.get_warehouse(warehouse_id)
        if warehouse is None:
            raise WarehouseNotFound(f"Склад {warehouse_id} не найден")
        return warehouse

    async def list_warehouses(
        self, *, active_only: bool = False
    ) -> Sequence[Warehouse]:
        """Получить список складов в порядке возрастания идентификатора.

        Args:
            active_only: Ограничить список активными складами.

        Returns:
            Склады, подходящие под заданный фильтр.
        """
        return await self.repo.list_warehouses(active_only=active_only)

    async def update_warehouse(
        self, warehouse_id: UUID, data: WarehouseUpdate
    ) -> Warehouse:
        """Частично обновить название или адрес склада.

        Args:
            warehouse_id: UUID склада.
            data: Новые значения полей склада.

        Returns:
            Склад с сохранёнными изменениями.

        Raises:
            WarehouseUpdateEmpty: Все поля пропущены или имеют значение `None`.
            WarehouseNotFound: Склад с таким идентификатором отсутствует.
            WarehouseNameAlreadyExists: Новое название склада уже занято.
            WarehouseAddressAlreadyExists: По новому адресу уже есть склад.
        """
        fields = data.model_dump(exclude_unset=True, exclude_none=True)
        if not fields:
            raise WarehouseUpdateEmpty(
                "Укажите хотя бы одно поле для обновления склада"
            )

        async with self._transaction():
            warehouse = await self.repo.update_warehouse(warehouse_id, **fields)
            if warehouse is None:
                raise WarehouseNotFound(f"Склад {warehouse_id} не найден")
            return warehouse

    async def delete_warehouse(self, warehouse_id: UUID) -> None:
        """Удалить склад без связанных записей.

        Args:
            warehouse_id: UUID удаляемого склада.

        Raises:
            WarehouseNotFound: Склад с таким идентификатором отсутствует.
            WarehouseHasDependencies: На склад ссылаются связанные записи.
        """
        async with self._transaction():
            if not await self.repo.delete_warehouse(warehouse_id):
                raise WarehouseNotFound(f"Склад {warehouse_id} не найден")

    @asynccontextmanager
    async def _transaction(self) -> AsyncGenerator[None]:
        """Зафиксировать изменение склада или откатить транзакцию при ошибке.

        Yields:
            Управление операции записи в сессии репозитория.

        Raises:
            WarehouseNameAlreadyExists: Нарушена уникальность названия склада.
            WarehouseAddressAlreadyExists: Нарушена уникальность адреса склада.
            WarehouseHasDependencies: Удалению склада препятствуют связанные записи.
            IntegrityError: Нарушено другое ограничение целостности БД.
        """
        try:
            yield
            await self.repo.session.commit()
        except BaseException as exc:
            await self.repo.session.rollback()
            if isinstance(exc, IntegrityError) and exc.orig is not None:
                error = exc.driver_exception
                if isinstance(error, UniqueViolationError):
                    constraint = getattr(error, "constraint_name", None)
                    if constraint == "uq_warehouses_name":
                        raise WarehouseNameAlreadyExists(
                            "Склад с таким названием уже существует"
                        ) from exc
                    if constraint == "uq_warehouses_address":
                        raise WarehouseAddressAlreadyExists(
                            "Склад по этому адресу уже существует"
                        ) from exc
                if isinstance(error, ForeignKeyViolationError):
                    raise WarehouseHasDependencies(
                        "У склада есть связанные записи"
                    ) from exc
            raise
