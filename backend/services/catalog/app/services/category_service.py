from typing import Annotated, override

from fastapi import Depends

from app.models.category import Category
from app.repositories.category_repo import CategoryRepo, CategoryRepoDep
from app.repositories.product_repo import ProductRepo, ProductRepoDep
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.services.exceptions import CategoryHasProductsError
from libs.base_service import BaseService
from libs.exceptions import AlreadyExistsError


class CategoryService(
    BaseService[Category, CategoryCreate, CategoryUpdate, CategoryRead]
):
    """Управляет категориями каталога и проверяет ограничения на их изменение."""

    read_schema = CategoryRead
    repo: CategoryRepo

    def __init__(self, repo: CategoryRepo, product_repo: ProductRepo) -> None:
        """Создать сервис управления категориями.

        Args:
            repo: Репозиторий категорий.
            product_repo: Репозиторий для проверки наличия товаров в категории.
        """
        super().__init__(repo)
        self.product_repo = product_repo

    async def _ensure_name_free(self, name: str) -> None:
        """Проверить, что название категории свободно.

        Args:
            name: Название, которое нужно проверить.

        Raises:
            AlreadyExistsError: Категория с таким названием уже существует.
        """
        if await self.repo.get_by_name(name):
            raise AlreadyExistsError(f"Category with name {name} already exists")

    @override
    async def create(self, data: CategoryCreate) -> CategoryRead:
        """Создать категорию с уникальным названием.

        Args:
            data: Данные новой категории.

        Returns:
            Сохранённая категория.

        Raises:
            AlreadyExistsError: Категория с таким названием уже существует.
        """
        await self._ensure_name_free(data.name)
        return await super().create(data)

    @override
    async def update(self, id: int, data: CategoryUpdate) -> CategoryRead:
        """Обновить переданные поля категории.

        Args:
            id: Идентификатор категории.
            data: Поля для обновления.

        Returns:
            Категория после сохранения изменений.

        Raises:
            NotFoundError: Категория с указанным идентификатором отсутствует.
            AlreadyExistsError: Новое название уже занято другой категорией.
        """
        category = await self._get_or_raise(id)
        if data.name is not None and data.name != category.name:
            await self._ensure_name_free(data.name)
        category = await self.repo.update(category, data)
        return CategoryRead.model_validate(category)

    @override
    async def delete(self, id: int) -> None:
        """Удалить категорию, в которой нет товаров.

        Args:
            id: Идентификатор удаляемой категории.

        Raises:
            NotFoundError: Категория с указанным идентификатором отсутствует.
            CategoryHasProductsError: К категории привязан хотя бы один товар.
        """
        category = await self._get_or_raise(id)
        if await self.product_repo.get_list_by_category(id, limit=1):
            raise CategoryHasProductsError(f"Category with id={id} has products")
        await self.repo.delete(category)


def get_category_service(
    repo: CategoryRepoDep,
    product_repo: ProductRepoDep,
) -> CategoryService:
    """Создать сервис категорий для текущего запроса.

    Args:
        repo: Репозиторий категорий текущего запроса.
        product_repo: Репозиторий товаров текущего запроса.

    Returns:
        Сервис категорий с переданными репозиториями.
    """
    return CategoryService(repo, product_repo)


CategoryServiceDep = Annotated[CategoryService, Depends(get_category_service)]
