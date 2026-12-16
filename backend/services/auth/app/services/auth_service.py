from typing import Annotated

from fastapi import Depends
from jwt import InvalidTokenError

from app.core.config import settings
from app.repositories.user_repo import UserRepoDep
from app.schemas.token import RefreshTokenRequest, TokenInfo
from app.schemas.user import UserRead
from app.services.exceptions import (
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    NotFoundError,
)
from app.services.token_store import TokenStoreDep
from app.utils.jwt_token import decode_token, encode_token
from app.utils.security import dummy_hash, verify_password
from libs.schemas.payload import PayloadInfo


class AuthService:
    """Проверяет учётные данные, управляет токенами и читает профиль пользователя."""

    def __init__(self, user_repo: UserRepoDep, store: TokenStoreDep):
        """Создать сервис аутентификации с его зависимостями.

        Args:
            user_repo: Репозиторий для поиска учётных записей.
            store: Хранилище для регистрации и отзыва refresh-токенов.
        """
        self.user_repo = user_repo
        self.store = store

    async def _issue_tokens(self, user_id: str) -> TokenInfo:
        """Выпустить пару JWT и зарегистрировать refresh-токен в хранилище.

        Args:
            user_id: Строковый идентификатор пользователя для поля `sub`.

        Returns:
            Пара подписанных access- и refresh-токенов.
        """
        payload = {"sub": user_id}
        access = encode_token(payload, settings.jwt_access_token_type)
        refresh = encode_token(payload, settings.jwt_refresh_token_type)
        await self.store.save(user_id, refresh.jti, refresh.expires_at)
        return TokenInfo(access_token=access.token, refresh_token=refresh.token)

    async def authenticate_user(self, email: str, password: str) -> TokenInfo:
        """Проверить учётные данные и выдать токены для входа.

        Args:
            email: Адрес электронной почты пользователя.
            password: Пароль, введённый при входе.

        Returns:
            Пара access- и refresh-токенов для найденного пользователя.

        Raises:
            InvalidCredentialsError: Пользователь отсутствует или пароль неверен.
        """
        existed = await self.user_repo.get_user_by_email(email)
        if not existed:
            verify_password(password, dummy_hash)
            raise InvalidCredentialsError("Wrong email or password")

        if not verify_password(password, existed.hashed_password):
            raise InvalidCredentialsError("Wrong email or password")

        return await self._issue_tokens(str(existed.id))

    async def refresh_token(self, data: RefreshTokenRequest) -> TokenInfo:
        """Погасить текущий refresh-токен и выдать новую пару токенов.

        Args:
            data: Запрос с refresh-токеном, который нужно обменять.

        Returns:
            Новая пара access- и refresh-токенов.

        Raises:
            InvalidRefreshTokenError: JWT не прошёл проверку или его идентификатор
                отсутствует в хранилище. Во втором случае отзываются все
                refresh-токены пользователя.
            NotFoundError: Учётная запись, которой выдан токен, отсутствует.
        """
        try:
            payload = decode_token(
                data.refresh_token, expected_type=settings.jwt_refresh_token_type
            )
        except InvalidTokenError as e:
            raise InvalidRefreshTokenError("Invalid refresh token") from e

        if not await self.store.consume(payload["jti"]):
            await self.store.revoke_all(payload["sub"])
            raise InvalidRefreshTokenError("Invalid refresh token")

        if not await self.user_repo.get_user_by_id(int(payload["sub"])):
            raise NotFoundError("User not found")

        return await self._issue_tokens(payload["sub"])

    async def logout(self, data: RefreshTokenRequest) -> None:
        """Отозвать refresh-токен, если он проходит проверку JWT.

        Args:
            data: Запрос с refresh-токеном для отзыва.
        """
        try:
            payload = decode_token(
                data.refresh_token,
                expected_type=settings.jwt_refresh_token_type,
            )
        except InvalidTokenError:
            return
        await self.store.revoke(payload["sub"], payload["jti"])

    async def logout_all(self, payload: PayloadInfo) -> None:
        """Отозвать все refresh-токены текущего пользователя.

        Args:
            payload: Данные access-токена с идентификатором пользователя в `sub`.
        """
        await self.store.revoke_all(payload.sub)

    async def get_me(self, payload: PayloadInfo) -> UserRead:
        """Найти профиль пользователя по идентификатору из access-токена.

        Args:
            payload: Данные access-токена с идентификатором пользователя в `sub`.

        Returns:
            Профиль найденного пользователя.

        Raises:
            NotFoundError: Учётная запись пользователя отсутствует.
        """
        user = await self.user_repo.get_user_by_id(int(payload.sub))
        if not user:
            raise NotFoundError("User not found")
        return UserRead.model_validate(user, extra="ignore")


def get_auth_service(user_repo: UserRepoDep, token_store: TokenStoreDep) -> AuthService:
    """Создать сервис аутентификации для текущего запроса.

    Args:
        user_repo: Репозиторий для поиска пользователей.
        token_store: Хранилище refresh-токенов.

    Returns:
        Сервис аутентификации с переданными зависимостями.
    """
    return AuthService(user_repo, token_store)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
