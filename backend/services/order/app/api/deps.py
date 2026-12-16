from typing import Annotated

from fastapi import Depends
from fastapi.security.http import HTTPAuthorizationCredentials

from app.core.cart_client import CartClientDep
from app.core.config import settings
from app.core.rabbit import RabbitDep
from app.repositories.order_repo import OrderRepoDep
from app.services.order_service import OrderService
from libs.deps import Auth, bearer
from libs.schemas.payload import PayloadInfo

auth = Auth(public_key=settings.jwt_public_key_path.read_text())

CurrentUserDep = Annotated[PayloadInfo, Depends(auth.current_user)]

TokenDep = Annotated[HTTPAuthorizationCredentials, Depends(bearer)]


def get_order_service(
    repo: OrderRepoDep,
    cart_client: CartClientDep,
    rabbit: RabbitDep,
) -> OrderService:
    """Создать сервис заказов для текущего запроса.

    Args:
        repo: Репозиторий заказов, использующий сессию запроса.
        cart_client: Клиент для получения корзины пользователя.
        rabbit: Клиент RabbitMQ для отправки событий о заказах.

    Returns:
        Сервис оформления заказов с переданными зависимостями.
    """
    return OrderService(repo, cart_client, rabbit)


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
