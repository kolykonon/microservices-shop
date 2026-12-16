from datetime import datetime, timedelta

import pytest
from jwt.exceptions import InvalidTokenError

from app.core.config import settings
from app.utils.jwt_token import (
    _calculate_lifetime,
    _form_jwt_payload,
    encode_token,
)


@pytest.fixture(scope="module")
def payload():
    """Подготовить исходные данные для тестов выпуска JWT.

    Returns:
        Словарь с тестовым идентификатором пользователя в поле `sub`.
    """
    return {"sub": 15}


def test_calculate_lifetime():
    """Проверить сроки действия обоих типов JWT и отклонение неизвестного типа."""
    assert _calculate_lifetime(settings.jwt_access_token_type) == timedelta(
        minutes=settings.jwt_access_token_expire_minutes
    )
    assert _calculate_lifetime(settings.jwt_refresh_token_type) == timedelta(
        days=settings.jwt_refresh_token_expire_days
    )
    with pytest.raises(InvalidTokenError):
        _calculate_lifetime("invalid_token_type")


def test_form_jwt_payload(payload):
    """Проверить значения и типы служебных полей access-токена.

    Args:
        payload: Исходные тестовые данные для формирования JWT.
    """
    formed_payload = _form_jwt_payload(payload, settings.jwt_access_token_type)
    assert isinstance(formed_payload["iat"], datetime)
    assert isinstance(formed_payload["exp"], datetime)
    assert formed_payload["exp"] > formed_payload["iat"]
    assert formed_payload["iss"] == "auth-service"
    assert formed_payload["aud"] == "shop"
    assert isinstance(formed_payload["jti"], str)
    assert formed_payload["token_type"] == settings.jwt_access_token_type


def test_encode_token(payload):
    """Проверить типы токена, его идентификатора и времени истечения при выпуске.

    Args:
        payload: Исходные тестовые данные для выпуска JWT.
    """
    access_token = encode_token(payload, settings.jwt_access_token_type)
    assert isinstance(access_token.jti, str)
    assert isinstance(access_token.token, str)
    assert isinstance(access_token.expires_at, int)
