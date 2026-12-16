from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.order import OrderStatus


class OrderItemRead(BaseModel):
    """Данные позиции заказа в ответе API."""

    model_config = ConfigDict(from_attributes=True)

    product_id: int
    quantity: int
    price: Decimal


class OrderRead(BaseModel):
    """Данные сохранённого заказа с позициями и датами изменений."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: OrderStatus
    total_price: Decimal
    items: list[OrderItemRead]
    created_at: datetime
    updated_at: datetime
