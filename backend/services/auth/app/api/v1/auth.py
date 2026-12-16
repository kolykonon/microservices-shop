from fastapi import APIRouter, Form, status
from fastapi.security import OAuth2PasswordBearer

from app.api.deps import CurrentUserDep
from app.schemas.token import RefreshTokenRequest, TokenInfo
from app.schemas.user import UserCreate, UserRead
from app.services.auth_service import (
    AuthServiceDep,
)
from app.services.user_service import (
    UserServiceDep,
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login", refreshUrl="/api/v1/auth/refresh"
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenInfo)
async def login(
    auth_service: AuthServiceDep, email: str = Form(...), password: str = Form(...)
):
    """Войти по email и паролю.

    Args:
        auth_service: Сервис аутентификации.
        email: Адрес электронной почты из формы входа.
        password: Пароль из формы входа.

    Returns:
        Пара access- и refresh-токенов.

    Raises:
        InvalidCredentialsError: Email или пароль неверны.
    """
    return await auth_service.authenticate_user(email=email, password=password)


@router.post("/refresh", response_model=TokenInfo)
async def refresh(data: RefreshTokenRequest, auth_service: AuthServiceDep):
    """Обменять refresh-токен на новую пару токенов.

    Args:
        data: Тело запроса с текущим refresh-токеном.
        auth_service: Сервис аутентификации.

    Returns:
        Новая пара access- и refresh-токенов.

    Raises:
        InvalidRefreshTokenError: Refresh-токен недействителен или уже использован.
        NotFoundError: Пользователь, которому выдан токен, отсутствует.
    """
    return await auth_service.refresh_token(data)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(data: RefreshTokenRequest, auth_service: AuthServiceDep):
    """Выйти из сессии, отозвав её refresh-токен.

    Args:
        data: Тело запроса с refresh-токеном сессии.
        auth_service: Сервис аутентификации.
    """
    return await auth_service.logout(data)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(
    payload: CurrentUserDep,
    auth_service: AuthServiceDep,
):
    """Отозвать все refresh-токены текущего пользователя.

    Args:
        payload: Данные проверенного access-токена пользователя.
        auth_service: Сервис аутентификации.
    """
    await auth_service.logout_all(payload)


@router.get("/me", response_model=UserRead)
async def me(
    payload: CurrentUserDep,
    auth_service: AuthServiceDep,
):
    """Получить профиль текущего пользователя.

    Args:
        payload: Данные проверенного access-токена пользователя.
        auth_service: Сервис аутентификации.

    Returns:
        Профиль пользователя.

    Raises:
        NotFoundError: Учётная запись пользователя отсутствует.
    """
    return await auth_service.get_me(payload)


@router.post("/register", response_model=UserRead)
async def register(user_service: UserServiceDep, data: UserCreate):
    """Зарегистрировать пользователя по email и паролю.

    Args:
        user_service: Сервис управления учётными записями.
        data: Данные для регистрации.

    Returns:
        Профиль зарегистрированного пользователя.

    Raises:
        AlreadyExistsError: Указанный email уже занят.
    """
    return await user_service.create_user(data)
