from pydantic import BaseModel


class TokenInfo(BaseModel):
    """Ответ API с access-токеном, refresh-токеном и типом токена."""

    access_token: str
    refresh_token: str
    token_type: str = "Bearer"


class IssuedToken(BaseModel):
    """Подписанный JWT, его идентификатор и время истечения в секундах Unix."""

    token: str
    jti: str
    expires_at: int


class RefreshTokenRequest(BaseModel):
    """Тело запроса на обновление или отзыв refresh-токена."""

    refresh_token: str
