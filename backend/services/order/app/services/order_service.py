from app.core.cart_client import CartClient
from app.models import Order, OrderItem
from app.repositories.order_repo import OrderRepo
from app.schemas.order import OrderRead
from app.services.exceptions import EmptyCartError
from libs.events import OrderCreated
from libs.rabbit import Rabbit


class OrderService:
    """Оформляет заказы из пользовательских корзин."""

    def __init__(
        self, repo: OrderRepo, cart_client: CartClient, rabbit: Rabbit
    ) -> None:
        """Создать сервис оформления заказов.

        Args:
            repo: Репозиторий заказов.
            cart_client: Клиент для получения корзины пользователя.
            rabbit: Клиент RabbitMQ для публикации событий о заказах.
        """
        self.repo = repo
        self.cart_client = cart_client
        self.rabbit = rabbit

    async def create_from_cart(self, user_id: int, token: str) -> OrderRead:
        """Сохранить заказ из корзины и опубликовать событие о его создании.

        Args:
            user_id: Идентификатор пользователя, оформляющего заказ.
            token: Access-токен пользователя для запроса корзины.

        Returns:
            Сохранённый заказ с позициями корзины.

        Raises:
            EmptyCartError: В корзине нет позиций для оформления заказа.
            HTTPError: Запрос корзины не выполнен или получен ошибочный статус.
            JSONDecodeError: Ответ сервиса корзины не удалось разобрать как JSON.
            ValidationError: Данные корзины или заказа не соответствуют схеме.
            SQLAlchemyError: Не удалось сохранить или загрузить заказ.
            AMQPError: Ошибка брокера при публикации события после сохранения заказа.
        """
        cart = await self.cart_client.get_cart(token)
        if not cart.items:
            raise EmptyCartError("Cart is empty")
        order = Order(
            user_id=user_id,
            total_price=cart.total_price,
            items=[
                OrderItem(
                    product_id=item.product.id,
                    quantity=item.quantity,
                    price=item.product.price,
                )
                for item in cart.items
            ],
        )
        order = await self.repo.create_order(order)
        await self.rabbit.publish(
            OrderCreated(
                user_id=user_id,
                order_id=order.id,
                created_at=order.created_at,
            )
        )
        return OrderRead.model_validate(order)
