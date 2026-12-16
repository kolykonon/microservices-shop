from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.core.config import settings
from app.core.redis import RedisDep
from app.schemas.cart import Cart, CartItem


class CartRepo:
    """Хранит позиции корзин пользователей в Redis."""

    def __init__(
        self,
        redis_client: Redis,
        cart_ttl: int,
    ) -> None:
        """Создать репозиторий с заданным сроком жизни корзины.

        Args:
            redis_client: Асинхронный клиент Redis для работы с корзинами.
            cart_ttl: Срок жизни корзины в секундах.
        """
        self._redis_client: Redis = redis_client
        self.cart_ttl: int = cart_ttl

    @staticmethod
    def _get_cart_key(user_id: int) -> str:
        """Сформировать ключ корзины в Redis.

        Args:
            user_id: Идентификатор владельца корзины.

        Returns:
            Ключ корзины пользователя.
        """
        return f"cart:{user_id}"

    async def add_to_cart(
        self,
        user_id: int,
        data: CartItem,
    ) -> int:
        """Увеличить количество товара в корзине и продлить её срок жизни.

        Args:
            user_id: Идентификатор владельца корзины.
            data: Товар и количество единиц для добавления.

        Returns:
            Количество единиц товара в корзине после добавления.
        """
        cart_key = self._get_cart_key(user_id)
        async with self._redis_client.pipeline() as pipe:
            _ = pipe.hincrby(
                name=cart_key,
                key=str(data.product_id),
                amount=data.quantity,
            )
            _ = pipe.expire(
                name=cart_key,
                time=self.cart_ttl,
            )
            new_quantity, _ = await pipe.execute()
        return int(new_quantity)

    async def set_quantity(
        self,
        user_id: int,
        product_id: int,
        quantity: int,
    ) -> bool:
        """Заменить количество товара и продлить срок жизни корзины.

        Args:
            user_id: Идентификатор владельца корзины.
            product_id: Идентификатор товара.
            quantity: Новое количество единиц товара.

        Returns:
            True, если позиция найдена и обновлена.
        """
        cart_key = self._get_cart_key(user_id)
        if not await self._redis_client.hexists(cart_key, str(product_id)):
            return False
        async with self._redis_client.pipeline() as pipe:
            _ = pipe.hset(
                name=cart_key,
                key=str(product_id),
                value=quantity,
            )
            _ = pipe.expire(
                name=cart_key,
                time=self.cart_ttl,
            )
            await pipe.execute()
        return True

    async def clear_cart(
        self,
        user_id: int,
    ) -> bool:
        """Удалить корзину пользователя из Redis.

        Args:
            user_id: Идентификатор владельца корзины.

        Returns:
            True, если ключ корзины был удалён.
        """
        cart_key = self._get_cart_key(user_id)
        deleted = await self._redis_client.delete(cart_key)
        return bool(deleted)

    async def remove_from_cart(
        self,
        user_id: int,
        product_id: int,
    ) -> bool:
        """Удалить позицию и продлить срок жизни оставшейся корзины.

        Args:
            user_id: Идентификатор владельца корзины.
            product_id: Идентификатор удаляемого товара.

        Returns:
            True, если позиция была удалена.
        """
        cart_key = self._get_cart_key(user_id)
        async with self._redis_client.pipeline() as pipe:
            _ = pipe.hdel(cart_key, str(product_id))
            _ = pipe.expire(
                name=cart_key,
                time=self.cart_ttl,
            )
            deleted, _ = await pipe.execute()
        return bool(deleted)

    async def get_cart(self, user_id: int) -> Cart:
        """Прочитать позиции корзины и продлить её срок жизни.

        Args:
            user_id: Идентификатор владельца корзины.

        Returns:
            Корзина с сохранёнными позициями или пустая корзина.
        """
        cart_key = self._get_cart_key(user_id)
        async with self._redis_client.pipeline() as pipe:
            _ = pipe.hgetall(cart_key)
            _ = pipe.expire(
                name=cart_key,
                time=self.cart_ttl,
            )
            result, _ = await pipe.execute()
        items = [
            CartItem(
                product_id=int(product_id),
                quantity=int(quantity),
            )
            for product_id, quantity in result.items()
            if product_id.isdigit() and quantity.isdigit() and int(quantity) > 0
        ]
        return Cart(items=items)


def get_cart_repo(rc: RedisDep) -> CartRepo:
    """Создать репозиторий корзины для текущего запроса.

    Args:
        rc: Клиент Redis из зависимостей запроса.

    Returns:
        Репозиторий с переданным клиентом и настроенным сроком жизни корзины.
    """
    return CartRepo(rc, settings.cart_ttl_seconds)


CartRepoDep = Annotated[CartRepo, Depends(get_cart_repo)]
