from typing import Annotated

from fastapi import Depends, Request
from httpx import AsyncClient

from app.schemas.cart import CartRead


class CartClient:
    """Получает содержимое корзины из сервиса cart."""

    def __init__(self, client: AsyncClient) -> None:
        """Создать клиент сервиса корзины.

        Args:
            client: HTTP-клиент с базовым URL сервиса корзины.
        """
        self.client: AsyncClient = client

    async def get_cart(self, token: str) -> CartRead:
        """Загрузить корзину пользователя по его access-токену.

        Args:
            token: Access-токен, который передаётся сервису корзины.

        Returns:
            Позиции корзины и рассчитанные сервисом итоги.

        Raises:
            HTTPError: Запрос не выполнен или получен ошибочный HTTP-статус.
            JSONDecodeError: Ответ сервиса не удалось разобрать как JSON.
            ValidationError: Ответ не соответствует схеме корзины.
        """
        result = await self.client.get(
            url="/cart/",
            headers={"Authorization": f"Bearer {token}"},
        )
        result.raise_for_status()
        return CartRead.model_validate(result.json())


def get_cart_client(request: Request) -> CartClient:
    """Создать клиент корзины для текущего запроса.

    Args:
        request: Запрос к приложению с HTTP-клиентом сервиса корзины.

    Returns:
        Клиент корзины, использующий общий пул HTTP-соединений.
    """
    return CartClient(request.app.state.cart_http_client)


CartClientDep = Annotated[CartClient, Depends(get_cart_client)]
