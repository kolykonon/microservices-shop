from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import SessionDep
from app.models.user import UserModel
from app.schemas.user import UserCreateDB, UserUpdateDB


class UserRepo:
    """Управляет записями пользователей в PostgreSQL."""

    def __init__(self, session: AsyncSession):
        """Создать репозиторий для заданной сессии.

        Args:
            session: Сессия SQLAlchemy для работы с записями пользователей.
        """
        self.session = session

    async def get_user_by_email(self, email: str) -> UserModel | None:
        """Найти учётную запись по email.

        Args:
            email: Адрес электронной почты пользователя.

        Returns:
            Найденная модель пользователя или `None`, если запись отсутствует.
        """
        query = select(UserModel).where(UserModel.email == email)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_user_by_id(self, id: int) -> UserModel | None:
        """Найти учётную запись по первичному ключу.

        Args:
            id: Идентификатор пользователя.

        Returns:
            Найденная модель пользователя или `None`, если запись отсутствует.
        """
        query = select(UserModel).where(UserModel.id == id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def create_user(self, data: UserCreateDB) -> UserModel:
        """Вставить запись пользователя в рамках текущей транзакции.

        Args:
            data: Email и хеш пароля нового пользователя.

        Returns:
            Модель пользователя с идентификатором, присвоенным базой данных.

        Raises:
            IntegrityError: При вставке нарушено ограничение целостности БД.
        """
        new_user = UserModel(**data.model_dump())
        self.session.add(new_user)
        await self.session.flush()
        return new_user

    async def update_user(self, user: UserModel, data: UserUpdateDB) -> UserModel:
        """Обновить переданные поля пользователя и зафиксировать транзакцию.

        Args:
            user: Модель пользователя из текущей сессии.
            data: Поля учётной записи, переданные для обновления.

        Returns:
            Модель пользователя, повторно загруженная из БД после записи.

        Raises:
            IntegrityError: При сохранении нарушено ограничение целостности БД.
        """
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(user, key, value)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def delete_user(self, user: UserModel) -> None:
        """Удалить запись пользователя и зафиксировать транзакцию.

        Args:
            user: Модель пользователя, которого нужно удалить.
        """
        await self.session.delete(user)
        await self.session.commit()


def get_user_repo(session: SessionDep) -> UserRepo:
    """Создать репозиторий пользователей для текущего запроса.

    Args:
        session: Сессия SQLAlchemy из зависимостей запроса.

    Returns:
        Репозиторий пользователей, использующий переданную сессию.
    """
    return UserRepo(session)


UserRepoDep = Annotated[UserRepo, Depends(get_user_repo)]
