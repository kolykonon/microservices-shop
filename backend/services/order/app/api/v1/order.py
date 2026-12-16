from fastapi import APIRouter, status

from app.api.deps import CurrentUserDep, OrderServiceDep, TokenDep
from app.schemas.order import OrderRead

router = APIRouter(prefix="/orders", tags=["order"])


@router.post("/", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: CurrentUserDep,
    token: TokenDep,
    order_service: OrderServiceDep,
) -> OrderRead:
    """Оформить заказ из корзины текущего пользователя.

    Args:
        payload: Данные проверенного access-токена.
        token: Учётные данные для передачи access-токена сервису корзины.
        order_service: Сервис оформления заказов.

    Returns:
        Данные созданного заказа.

    Raises:
        EmptyCartError: Пользователь пытается оформить пустую корзину.
    """
    return await order_service.create_from_cart(int(payload.sub), token.credentials)
