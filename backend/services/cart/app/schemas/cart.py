from decimal import Decimal

from pydantic import BaseModel, Field


class CartItem(BaseModel):
    """Позиция корзины с идентификатором товара и количеством единиц."""

    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class Cart(BaseModel):
    """Корзина в представлении репозитория."""

    items: list[CartItem]


class CartItemAdd(BaseModel):
    """Данные для добавления товара в корзину."""

    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, gt=0, le=99)


class CartItemUpdate(BaseModel):
    """Новое количество единиц товара в корзине."""

    quantity: int = Field(gt=0, le=99)


class ProductRead(BaseModel):
    """Сведения о товаре, полученные из каталога."""

    id: int
    name: str
    price: Decimal


class CartItemRead(BaseModel):
    """Позиция корзины со сведениями о товаре из каталога."""

    product: ProductRead
    quantity: int


class CartRead(BaseModel):
    """Ответ API с позициями, общим количеством и стоимостью товаров."""

    items: list[CartItemRead]
    total_quantity: int
    total_price: Decimal
