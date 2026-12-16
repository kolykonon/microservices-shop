from app.core.config import settings
from app.core.redis import redis_client
from app.repositories.cart_repo import CartRepo
from libs.events import OrderCreated


async def on_order_created(event: OrderCreated) -> None:
    """Очистить корзину пользователя после создания заказа.

    Args:
        event: Событие с идентификатором пользователя, оформившего заказ.
    """
    await CartRepo(redis_client, settings.cart_ttl_seconds).clear_cart(event.user_id)
