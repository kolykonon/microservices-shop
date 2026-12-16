import logging

from libs.events import OrderCreated

logger = logging.getLogger(__name__)


async def on_order_created(event: OrderCreated) -> None:
    """Отправляет лог, когда пользователь создает заказ.

    :param event:
    :return:
    """
    logger.info(
        "Order %s created with user_id=%s at %s",
        event.order_id,
        event.user_id,
        event.created_at,
    )
