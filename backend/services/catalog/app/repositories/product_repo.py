from collections.abc import Sequence
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.db import SessionDep
from app.models.product import Product
from libs.base_repo import BaseRepo


class ProductRepo(BaseRepo[Product]):
    """Читает и сохраняет товары каталога в PostgreSQL."""

    model = Product

    async def get_by_name(self, name: str) -> Product | None:
        """Найти товар по точному названию.

        Args:
            name: Название товара.

        Returns:
            Найденный товар или `None`, если товар отсутствует.
        """
        query = select(self.model).where(self.model.name == name)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_id_with_category(self, id: int) -> Product | None:
        """Загрузить товар вместе с его категорией.

        Args:
            id: Идентификатор товара.

        Returns:
            Товар с загруженной категорией или `None`, если товар отсутствует.
        """
        query = (
            select(Product)
            .where(Product.id == id)
            .options(selectinload(Product.category))
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_list_by_category(
        self,
        category_id: int,
        offset: int = 0,
        limit: int = 100,
    ) -> Sequence[Product]:
        """Получить страницу товаров указанной категории.

        Args:
            category_id: Идентификатор категории.
            offset: Количество товаров категории, которые нужно пропустить.
            limit: Максимальное количество товаров на странице.

        Returns:
            Товары выбранной страницы в порядке идентификаторов.
        """
        query = (
            select(Product)
            .where(Product.category_id == category_id)
            .order_by(Product.id)
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_product_list_by_ids(self, ids: Sequence[int]) -> Sequence[Product]:
        """Найти товары по списку идентификаторов.

        Args:
            ids: Идентификаторы товаров для поиска.

        Returns:
            Товары, найденные по указанным идентификаторам.
        """
        query = select(self.model).where(self.model.id.in_(ids))
        result = await self.session.execute(query)
        return result.scalars().all()


def get_product_repo(session: SessionDep) -> ProductRepo:
    """Создать репозиторий товаров для текущего запроса.

    Args:
        session: Сессия SQLAlchemy текущего запроса.

    Returns:
        Репозиторий товаров, использующий переданную сессию.
    """
    return ProductRepo(session)


ProductRepoDep = Annotated[ProductRepo, Depends(get_product_repo)]
