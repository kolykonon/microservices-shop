from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.core.config import settings

redis_client: Redis = Redis.from_url(settings.redis_url, decode_responses=True)


async def get_redis() -> AsyncIterator[Redis]:
    """Предоставить общий клиент Redis как зависимость запроса.

    Yields:
        Клиент Redis с настроенным декодированием ответов.
    """
    yield redis_client


RedisDep = Annotated[
    Redis,
    Depends(dependency=get_redis),
]
