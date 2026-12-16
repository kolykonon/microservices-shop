from typing import Annotated

from fastapi import Depends
from sqlalchemy.exc import IntegrityError

from app.repositories.outbox_repo import OutboxRepo, OutboxRepoDep
from app.repositories.user_repo import UserRepoDep
from app.schemas.user import (
    UserCreate,
    UserCreateDB,
    UserRead,
    UserUpdate,
    UserUpdateDB,
)
from app.services.exceptions import AlreadyExistsError, NotFoundError
from app.services.token_store import RefreshTokenStore, TokenStoreDep
from app.utils.security import hash_password
from libs.events import UserRegistered


class UserService:
    """Управляет регистрацией, поиском, обновлением и удалением пользователей."""

    def __init__(
        self,
        repo: UserRepoDep,
        outbox: OutboxRepo,
        token_store: RefreshTokenStore,
    ):
        """Создать сервис управления пользователями с его зависимостями.

        Args:
            repo: Репозиторий учётных записей.
            outbox: Репозиторий событий, использующий ту же сессию БД, что и `repo`.
            token_store: Хранилище для отзыва refresh-токенов пользователя.
        """
        self.repo = repo
        self.outbox = outbox
        self.token_store = token_store

    async def get_user_by_email(self, email: str) -> UserRead | None:
        """Найти профиль пользователя по email.

        Args:
            email: Адрес электронной почты пользователя.

        Returns:
            Профиль пользователя или `None`, если учётная запись отсутствует.
        """
        user = await self.repo.get_user_by_email(email)
        if not user:
            return None
        return UserRead.model_validate(user)

    async def create_user(self, data: UserCreate) -> UserRead:
        """Зарегистрировать пользователя и записать событие регистрации в outbox.

        Args:
            data: Email и пароль для новой учётной записи.

        Returns:
            Профиль пользователя после сохранения учётной записи и события.

        Raises:
            AlreadyExistsError: Указанный email уже занят.
        """
        existed_user = await self.get_user_by_email(data.email)

        if existed_user:
            raise AlreadyExistsError(f"User with email {data.email} already exists")

        hashed_password = hash_password(data.password.get_secret_value())
        user_db_schema = UserCreateDB(email=data.email, hashed_password=hashed_password)

        try:
            new_user = await self.repo.create_user(user_db_schema)
        except IntegrityError as e:
            await self.repo.session.rollback()
            raise AlreadyExistsError(
                f"User with email {data.email} already exists"
            ) from e

        self.outbox.add(UserRegistered(user_id=new_user.id, email=new_user.email))
        await self.repo.session.commit()
        await self.repo.session.refresh(new_user)
        return UserRead.model_validate(new_user)

    async def update_user(self, user_id: int, data: UserUpdate) -> UserRead:
        """Обновить данные пользователя и отозвать refresh-токены при смене пароля.

        Args:
            user_id: Идентификатор пользователя.
            data: Поля для обновления. Переданный пароль заменяется хешем в `data`.

        Returns:
            Профиль пользователя после сохранения изменений.

        Raises:
            NotFoundError: Учётная запись пользователя отсутствует.
            IntegrityError: При сохранении нарушено ограничение целостности БД.
        """
        existed = await self.repo.get_user_by_id(user_id)
        if not existed:
            raise NotFoundError(f"User with id={user_id} not found")

        if data.password:
            data.password = hash_password(data.password)
            await self.token_store.revoke_all(str(user_id))

        user_db_schema = UserUpdateDB(**data.model_dump(exclude_unset=True))
        await self.repo.update_user(existed, user_db_schema)
        return UserRead.model_validate(existed)

    async def delete_user(self, user_id: int) -> None:
        """Удалить учётную запись и отозвать её refresh-токены.

        Args:
            user_id: Идентификатор удаляемого пользователя.

        Raises:
            NotFoundError: Учётная запись пользователя отсутствует.
        """
        existed = await self.repo.get_user_by_id(user_id)
        if not existed:
            raise NotFoundError(f"User with id={user_id} not found")
        await self.repo.delete_user(existed)
        await self.token_store.revoke_all(str(user_id))


def get_user_service(
    repo: UserRepoDep,
    outbox: OutboxRepoDep,
    token_store: TokenStoreDep,
) -> UserService:
    """Создать сервис управления пользователями для текущего запроса.

    Args:
        repo: Репозиторий учётных записей.
        outbox: Репозиторий событий регистрации.
        token_store: Хранилище refresh-токенов.

    Returns:
        Сервис пользователей с переданными зависимостями.
    """
    return UserService(repo, outbox, token_store)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
