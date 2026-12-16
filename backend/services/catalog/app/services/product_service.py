from collections.abc import Sequence
from typing import Annotated, override

from fastapi import Depends

from app.models.product import Product
from app.repositories.category_repo import CategoryRepo, CategoryRepoDep
from app.repositories.product_repo import ProductRepo, ProductRepoDep
from app.schemas.product import (
    ProductCreate,
    ProductRead,
    ProductReadWithCategory,
    ProductUpdate,
)
from libs.base_service import BaseService
from libs.exceptions import AlreadyExistsError, NotFoundError


class ProductService(BaseService[Product, ProductCreate, ProductUpdate, ProductRead]):
    """Управляет товарами каталога и проверяет их связь с категориями."""

    read_schema = ProductRead
    repo: ProductRepo

    def __init__(self, repo: ProductRepo, category_repo: CategoryRepo) -> None:
        """Создать сервис управления товарами.

        Args:
            repo: Репозиторий товаров.
            category_repo: Репозиторий для проверки существования категорий.
        """
        super().__init__(repo)
        self.category_repo = category_repo

    async def _ensure_name_free(self, name: str) -> None:
        """Проверить, что название товара свободно.

        Args:
            name: Название, которое нужно проверить.

        Raises:
            AlreadyExistsError: Товар с таким названием уже существует.
        """
        if await self.repo.get_by_name(name):
            raise AlreadyExistsError(f"Product with name {name} already exists")

    async def _ensure_category_exists(self, category_id: int) -> None:
        """Проверить существование категории.

        Args:
            category_id: Идентификатор проверяемой категории.

        Raises:
            NotFoundError: Категория с указанным идентификатором отсутствует.
        """
        if await self.category_repo.get_by_id(category_id) is None:
            raise NotFoundError(f"Category with id={category_id} not found")

    async def get_with_category(self, id: int) -> ProductReadWithCategory:
        """Получить товар вместе с его категорией.

        Args:
            id: Идентификатор товара.

        Returns:
            Сведения о товаре и его категории.

        Raises:
            NotFoundError: Товар с указанным идентификатором отсутствует.
        """
        product = await self.repo.get_by_id_with_category(id)
        if product is None:
            raise NotFoundError(f"Product with id={id} not found")
        return ProductReadWithCategory.model_validate(product)

    @override
    async def get_list(
        self,
        offset: int = 0,
        limit: int = 100,
        *,
        category_id: int | None = None,
    ) -> Sequence[ProductRead]:
        """Получить страницу товаров с необязательным фильтром по категории.

        Args:
            offset: Количество товаров, которые нужно пропустить.
            limit: Максимальное количество товаров на странице.
            category_id: Идентификатор категории для фильтрации.

        Returns:
            Товары выбранной страницы в порядке идентификаторов.

        Raises:
            NotFoundError: Указанная категория отсутствует.
        """
        if category_id is None:
            return await super().get_list(offset, limit)

        await self._ensure_category_exists(category_id)
        products = await self.repo.get_list_by_category(category_id, offset, limit)
        return [ProductRead.model_validate(product) for product in products]

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[ProductRead]:
        """Получить товары по списку идентификаторов.

        Args:
            ids: Идентификаторы товаров для поиска.

        Returns:
            Сведения о найденных товарах.
        """
        products = await self.repo.get_product_list_by_ids(ids)
        return [ProductRead.model_validate(product) for product in products]

    @override
    async def create(self, data: ProductCreate) -> ProductRead:
        """Создать товар с уникальным названием в существующей категории.

        Args:
            data: Название, цена и категория нового товара.

        Returns:
            Сохранённый товар.

        Raises:
            AlreadyExistsError: Товар с таким названием уже существует.
            NotFoundError: Указанная категория отсутствует.
        """
        await self._ensure_name_free(data.name)
        await self._ensure_category_exists(data.category_id)
        return await super().create(data)

    @override
    async def update(self, id: int, data: ProductUpdate) -> ProductRead:
        """Обновить переданные поля товара.

        Args:
            id: Идентификатор товара.
            data: Поля для обновления.

        Returns:
            Товар после сохранения изменений.

        Raises:
            NotFoundError: Товар или указанная категория отсутствует.
            AlreadyExistsError: Новое название уже занято другим товаром.
        """
        product = await self._get_or_raise(id)
        if data.name is not None and data.name != product.name:
            await self._ensure_name_free(data.name)
        if data.category_id is not None:
            await self._ensure_category_exists(data.category_id)
        product = await self.repo.update(product, data)
        return ProductRead.model_validate(product)


def get_product_service(
    repo: ProductRepoDep,
    category_repo: CategoryRepoDep,
) -> ProductService:
    """Создать сервис товаров для текущего запроса.

    Args:
        repo: Репозиторий товаров текущего запроса.
        category_repo: Репозиторий категорий текущего запроса.

    Returns:
        Сервис товаров с переданными репозиториями.
    """
    return ProductService(repo, category_repo)


ProductServiceDep = Annotated[ProductService, Depends(get_product_service)]
