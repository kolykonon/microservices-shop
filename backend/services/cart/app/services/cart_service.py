from decimal import Decimal
from typing import Annotated

from fastapi import Depends

from app.repositories.cart_repo import CartRepo, CartRepoDep
from app.schemas.cart import CartItem, CartItemAdd, CartItemRead, CartRead
from app.services.catalog_client import CatalogClient, CatalogClientDep
from app.services.exceptions import CartItemNotFoundError


class CartService:
    """Управляет корзиной и дополняет её данными о товарах из каталога."""

    def __init__(
        self,
        catalog_client: CatalogClient,
        cart_repo: CartRepo,
    ) -> None:
        """Создать сервис корзины с заданными зависимостями.

        Args:
            catalog_client: Клиент для получения сведений о товарах.
            cart_repo: Репозиторий для чтения и записи корзины.
        """
        self.catalog_client: CatalogClient = catalog_client
        self.cart_repo: CartRepo = cart_repo

    async def get_cart(self, user_id: int) -> CartRead:
        """Получить позиции корзины и рассчитать их количество и стоимость.

        Args:
            user_id: Идентификатор владельца корзины.

        Returns:
            Корзина со сведениями о товарах и рассчитанными итогами.

        Raises:
            HTTPError: Запрос сведений о товарах в каталоге завершился ошибкой.
        """
        cart = await self.cart_repo.get_cart(user_id)
        if not cart.items:
            return CartRead(total_quantity=0, total_price=Decimal(0), items=[])

        quantities = {item.product_id: item.quantity for item in cart.items}
        products = await self.catalog_client.get_cart_product_list(list(quantities))
        items = [
            CartItemRead(product=product, quantity=quantities[product.id])
            for product in products
        ]
        return CartRead(
            items=items,
            total_quantity=sum(item.quantity for item in items),
            total_price=sum(
                (item.product.price * item.quantity for item in items),
                Decimal(0),
            ),
        )

    async def add_to_cart(self, user_id: int, data: CartItemAdd) -> None:
        """Проверить наличие товара в каталоге и добавить его в корзину.

        Args:
            user_id: Идентификатор владельца корзины.
            data: Товар и количество единиц для добавления.

        Raises:
            HTTPError: Запрос сведений о товаре в каталоге завершился ошибкой.
        """
        await self.catalog_client.get_product_by_id(data.product_id)
        await self.cart_repo.add_to_cart(user_id, CartItem(**data.model_dump()))

    async def remove_from_cart(self, user_id: int, product_id: int) -> None:
        """Удалить позицию из корзины пользователя.

        Args:
            user_id: Идентификатор владельца корзины.
            product_id: Идентификатор удаляемого товара.

        Raises:
            CartItemNotFoundError: Товар отсутствует в корзине.
        """
        if not await self.cart_repo.remove_from_cart(user_id, product_id):
            raise CartItemNotFoundError(product_id)

    async def set_quantity(self, user_id: int, product_id: int, quantity: int) -> None:
        """Заменить количество единиц товара в существующей позиции.

        Args:
            user_id: Идентификатор владельца корзины.
            product_id: Идентификатор товара.
            quantity: Новое количество единиц товара.

        Raises:
            CartItemNotFoundError: Товар отсутствует в корзине.
        """
        if not await self.cart_repo.set_quantity(user_id, product_id, quantity):
            raise CartItemNotFoundError(product_id)

    async def clear_cart(self, user_id: int) -> None:
        """Удалить все позиции из корзины пользователя.

        Args:
            user_id: Идентификатор владельца корзины.
        """
        await self.cart_repo.clear_cart(user_id)


def get_cart_service(
    catalog_client: CatalogClientDep, cart_repo: CartRepoDep
) -> CartService:
    """Создать сервис корзины для текущего запроса.

    Args:
        catalog_client: Клиент каталога из зависимостей запроса.
        cart_repo: Репозиторий корзины из зависимостей запроса.

    Returns:
        Сервис корзины с переданными зависимостями.
    """
    return CartService(catalog_client, cart_repo)


CartServiceDep = Annotated[CartService, Depends(get_cart_service)]
