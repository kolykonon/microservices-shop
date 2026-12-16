from typing import Annotated

from fastapi import Depends
from starlette.requests import Request

from libs.rabbit import Rabbit


def get_rabbit(request: Request) -> Rabbit:
    """Получить клиент RabbitMQ из состояния приложения.

    Args:
        request: Запрос к приложению, установившему соединение с RabbitMQ.

    Returns:
        Клиент RabbitMQ, подключённый при запуске приложения.
    """
    return request.app.state.rabbit


RabbitDep = Annotated[Rabbit, Depends(get_rabbit)]
