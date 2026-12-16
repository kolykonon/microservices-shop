from libs.events import UserRegistered
from services.notifications.app.domain.handlers import logger


async def on_user_registered(event: UserRegistered) -> None:
    """
    Отправляет лог, когда пользователь создает заказ
    :param event: UserRegistered событие создания пользователя
    :return: None
    """
    logger.info(
        "User %s registered with id=%s",
        event.email,
        event.user_id,
    )
