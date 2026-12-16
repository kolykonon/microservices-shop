from decimal import Decimal

from pydantic import BaseModel


class ProductRead(BaseModel):
    """Данные товара, вложенные в ответ сервиса корзины."""

    id: int
    name: str
    price: Decimal


class CartItemRead(BaseModel):
    """Позиция корзины с данными товара и его количеством."""

    product: ProductRead
    quantity: int


class CartRead(BaseModel):
    """Ответ сервиса корзины с позициями, количеством и общей стоимостью."""

    items: list[CartItemRead]
    total_quantity: int
    total_price: Decimal
