import datetime
import uuid
from typing import Any

import jwt

from app.core.config import settings
from app.schemas.token import IssuedToken

JWT_PUBLIC_KEY = settings.jwt_public_key_path.read_text()
JWT_PRIVATE_KEY = settings.jwt_private_key_path.read_text()


def _calculate_lifetime(token_type: str) -> datetime.timedelta:
    """Получить срок действия JWT выбранного типа из настроек.

    Args:
        token_type: Настроенное имя типа access- или refresh-токена.

    Returns:
        Продолжительность действия токена.

    Raises:
        jwt.exceptions.InvalidTokenError: Тип токена отсутствует в настройках.
    """
    if token_type == settings.jwt_access_token_type:
        return datetime.timedelta(minutes=settings.jwt_access_token_expire_minutes)
    elif token_type == settings.jwt_refresh_token_type:
        return datetime.timedelta(days=settings.jwt_refresh_token_expire_days)
    else:
        raise jwt.exceptions.InvalidTokenError("Unknown token type")


def _form_jwt_payload(payload: dict[str, Any], token_type: str) -> dict[str, Any]:
    """Дополнить данные токена служебными полями JWT.

    Args:
        payload: Исходные данные токена, например идентификатор пользователя в `sub`.
        token_type: Настроенное имя типа access- или refresh-токена.

    Returns:
        Новый словарь с исходными данными и полями `iat`, `exp`, `iss`, `aud`,
        `jti` и `token_type`. Служебные поля заменяют одноимённые исходные значения.

    Raises:
        jwt.exceptions.InvalidTokenError: Тип токена отсутствует в настройках.
    """
    now = datetime.datetime.now(datetime.UTC)
    return {
        **payload,
        "iat": now,
        "exp": now + _calculate_lifetime(token_type),
        "iss": settings.jwt_token_issuer,
        "aud": settings.jwt_token_audience,
        "jti": str(uuid.uuid4()),
        "token_type": token_type,
    }


def encode_token(payload: dict[str, Any], token_type: str) -> IssuedToken:
    """Сформировать и подписать JWT закрытым ключом сервиса.

    Args:
        payload: Данные для включения в JWT. Для последующей проверки нужен `sub`.
        token_type: Настроенное имя типа access- или refresh-токена.

    Returns:
        Подписанный JWT, его идентификатор и время истечения в секундах Unix.

    Raises:
        jwt.exceptions.InvalidTokenError: Тип токена отсутствует в настройках.
    """
    token_data = _form_jwt_payload(payload, token_type)
    token = jwt.encode(
        payload=token_data,
        key=JWT_PRIVATE_KEY,
        algorithm=settings.jwt_encode_algorithm,
    )
    return IssuedToken(
        token=token,
        jti=token_data["jti"],
        expires_at=int(token_data["exp"].timestamp()),
    )


def decode_token(token: str, expected_type: str | None = None) -> dict[str, Any]:
    """Проверить подпись, срок действия и поля JWT, затем вернуть его данные.

    Args:
        token: Подписанный JWT для проверки.
        expected_type: Требуемое значение `token_type`. При `None` тип не проверяется.

    Returns:
        Декодированные данные валидного JWT.

    Raises:
        jwt.exceptions.InvalidTokenError: JWT не прошёл проверку или его тип отличается
            от ожидаемого.
    """
    payload = jwt.decode(
        jwt=token,
        key=JWT_PUBLIC_KEY,
        algorithms=[settings.jwt_encode_algorithm],
        audience=settings.jwt_token_audience,
        issuer=settings.jwt_token_issuer,
        options={"require": ["exp", "iat", "sub", "jti"]},
    )
    if expected_type is not None and payload.get("token_type") != expected_type:
        raise jwt.exceptions.InvalidTokenError("Unexpected token type")
    return payload
