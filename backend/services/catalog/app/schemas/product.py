from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.category import CategoryRead


class ProductCreate(BaseModel):
    """Данные для создания товара в существующей категории."""

    name: str = Field(min_length=1, max_length=255)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    category_id: int = Field(gt=0)


class ProductUpdate(BaseModel):
    """Поля, которые можно передать для обновления товара."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    category_id: int | None = Field(default=None, gt=0)


class ProductRead(BaseModel):
    """Сведения о товаре с идентификатором его категории."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: Decimal
    category_id: int
    created_at: datetime
    updated_at: datetime


class ProductReadWithCategory(ProductRead):
    """Сведения о товаре вместе с данными его категории."""

    category: CategoryRead
