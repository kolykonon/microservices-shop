from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from httpx import AsyncClient

from app.api.exception_handlers import register_exception_handlers
from app.api.v1 import router
from app.core.config import settings
from libs.rabbit import Rabbit


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Управлять подключениями к RabbitMQ и сервису корзины.

    Args:
        app: Приложение, в состоянии которого хранятся клиенты.

    Yields:
        Управление FastAPI после инициализации клиентов.
    """
    async with AsyncClient(base_url=settings.order_cart_url) as client:
        rabbit = await Rabbit.connect(settings.rabbit_url)
        app.state.rabbit = rabbit
        app.state.cart_http_client = client
        try:
            yield
        finally:
            await rabbit.close()


app: FastAPI = FastAPI(lifespan=lifespan)

app.include_router(router)
register_exception_handlers(app)


@app.get(path="/health")
def health() -> dict[str, str]:
    """Ответить на запрос проверки доступности приложения.

    Returns:
        Словарь со значением `ok` в поле `status`.
    """
    return {"status": "ok"}
