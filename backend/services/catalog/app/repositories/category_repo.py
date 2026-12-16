from typing import Annotated

from fastapi import Depends
from sqlalchemy import select

from app.core.db import SessionDep
from app.models.category import Category
from libs.base_repo import BaseRepo


class CategoryRepo(BaseRepo[Category]):
    """Читает и сохраняет категории каталога в PostgreSQL."""

    model = Category

    async def get_by_name(self, name: str) -> Category | None:
        """Найти категорию по точному названию.

        Args:
            name: Название категории.

        Returns:
            Найденная категория или `None`, если категория отсутствует.
        """
        query = select(self.model).where(self.model.name == name)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()


def get_category_repo(session: SessionDep) -> CategoryRepo:
    """Создать репозиторий категорий для текущего запроса.

    Args:
        session: Сессия SQLAlchemy текущего запроса.

    Returns:
        Репозиторий категорий, использующий переданную сессию.
    """
    return CategoryRepo(session)


CategoryRepoDep = Annotated[CategoryRepo, Depends(get_category_repo)]
