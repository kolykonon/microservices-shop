import time
from typing import Annotated

from fastapi import Depends

from app.core.redis import RedisDep


class RefreshTokenStore:
    """Хранит идентификаторы refresh-токенов в Redis для обмена и отзыва."""

    def __init__(self, redis: RedisDep):
        """Создать хранилище refresh-токенов.

        Args:
            redis: Клиент Redis для работы с токенами и индексом пользователей.
        """
        self.redis = redis

    @staticmethod
    def _to_str(value: bytes | str) -> str:
        """Привести значение из Redis к строке.

        Args:
            value: Строка или байты в кодировке UTF-8.

        Returns:
            Строковое значение.

        Raises:
            UnicodeDecodeError: Байты содержат недопустимую последовательность UTF-8.
        """
        return value.decode() if isinstance(value, bytes) else value

    @staticmethod
    def _token_key(jti: str) -> str:
        """Сформировать ключ записи отдельного refresh-токена.

        Args:
            jti: Идентификатор refresh-токена из одноимённого поля JWT.

        Returns:
            Ключ Redis, по которому хранится идентификатор владельца токена.
        """
        return f"auth:refresh:{jti}"

    @staticmethod
    def _user_key(user_id: str) -> bytes | str:
        """Сформировать ключ индекса refresh-токенов пользователя.

        Args:
            user_id: Строковый идентификатор пользователя.

        Returns:
            Ключ Redis для множества идентификаторов токенов пользователя,
            упорядоченных по времени истечения.
        """
        return f"auth:user:{user_id}:refresh"

    async def save(self, user_id: str, jti: str, expires_at: int) -> None:
        """Зарегистрировать действующий refresh-токен и обновить индекс владельца.

        Args:
            user_id: Идентификатор владельца токена.
            jti: Идентификатор refresh-токена.
            expires_at: Время истечения токена в секундах Unix.
        """
        now = int(time.time())
        ttl = expires_at - now
        if ttl <= 0:
            return

        user_key = self._user_key(user_id)
        async with self.redis.pipeline() as pipe:
            _ = pipe.set(self._token_key(jti), user_id, ex=ttl)
            _ = pipe.zadd(user_key, {jti: expires_at})
            _ = pipe.zremrangebyscore(user_key, 0, now)
            _ = pipe.expire(user_key, ttl)
            await pipe.execute()

    async def consume(self, jti: str) -> str | None:
        """Атомарно прочитать и удалить запись токена, затем обновить индекс.

        Args:
            jti: Идентификатор refresh-токена для однократного обмена.

        Returns:
            Идентификатор владельца или `None`, если запись токена отсутствует.
        """
        user_id = await self.redis.getdel(self._token_key(jti))
        if user_id:
            user_id = self._to_str(user_id)
            await self.redis.zrem(self._user_key(user_id), jti)
            return user_id
        else:
            return None

    async def revoke(self, user_id: str, jti: str) -> None:
        """Удалить запись refresh-токена и убрать его из индекса владельца.

        Args:
            user_id: Идентификатор владельца токена.
            jti: Идентификатор refresh-токена для отзыва.
        """
        async with self.redis.pipeline() as pipe:
            _ = pipe.delete(self._token_key(jti))
            _ = pipe.zrem(self._user_key(user_id), jti)
            await pipe.execute()

    async def revoke_all(self, user_id: str) -> None:
        """Отозвать refresh-токены, перечисленные в индексе, и удалить индекс.

        Args:
            user_id: Идентификатор пользователя, чьи токены нужно отозвать.
        """
        user_key = self._user_key(user_id)
        user_jtis = await self.redis.zrange(user_key, 0, -1)
        async with self.redis.pipeline() as pipe:
            for jti in user_jtis:
                if isinstance(jti, bytes):
                    jti = jti.decode()
                _ = pipe.delete(self._token_key(jti))  # pyright: ignore[reportArgumentType]
            _ = pipe.delete(user_key)
            await pipe.execute()


def get_token_store(
    redis: RedisDep,
) -> RefreshTokenStore:
    """Создать хранилище refresh-токенов для текущего запроса.

    Args:
        redis: Клиент Redis из зависимостей запроса.

    Returns:
        Хранилище refresh-токенов, использующее переданный клиент.
    """
    return RefreshTokenStore(redis)


TokenStoreDep = Annotated[RefreshTokenStore, Depends(get_token_store)]
