from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    """Данные для создания категории."""

    name: str = Field(min_length=1, max_length=255)


class CategoryUpdate(BaseModel):
    """Поля, которые можно передать для обновления категории."""

    name: str | None = Field(default=None, min_length=1, max_length=255)


class CategoryRead(BaseModel):
    """Сведения о категории, возвращаемые клиенту."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
    updated_at: datetime
