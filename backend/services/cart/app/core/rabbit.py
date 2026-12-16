from typing import Annotated

from fastapi import Depends
from starlette.requests import Request

from libs.rabbit import Rabbit


def get_rabbit(request: Request) -> Rabbit:
    """Получить клиент RabbitMQ из состояния приложения.

    Args:
        request: Текущий HTTP-запрос.

    Returns:
        Клиент RabbitMQ, созданный при запуске приложения.
    """
    return request.app.state.rabbit


RabbitDep = Annotated[Rabbit, Depends(get_rabbit)]
