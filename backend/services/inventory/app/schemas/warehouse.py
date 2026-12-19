import re
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

NonBlankText = Annotated[str, Field(pattern=r"\S")]
TextWithoutDigits = Annotated[str, Field(pattern=re.compile(r"^(?=\s*\S)\D+$"))]


class WarehouseCreate(BaseModel):
    """Название и обязательные компоненты адреса для создания активного склада."""

    model_config = ConfigDict(extra="forbid")

    name: TextWithoutDigits = Field(min_length=1, max_length=100)
    country: TextWithoutDigits = Field(min_length=1, max_length=30)
    region: TextWithoutDigits = Field(min_length=1, max_length=50)
    city: TextWithoutDigits = Field(min_length=1, max_length=50)
    street: NonBlankText = Field(min_length=1, max_length=100)
    building: NonBlankText = Field(min_length=1, max_length=25)
    postal_code: NonBlankText = Field(min_length=1, max_length=6)


class WarehouseUpdate(BaseModel):
    """Частичное обновление склада. Пропущенные поля и `None` игнорируются."""

    model_config = ConfigDict(extra="forbid")

    name: TextWithoutDigits | None = Field(default=None, min_length=1, max_length=100)
    country: TextWithoutDigits | None = Field(default=None, min_length=1, max_length=30)
    region: TextWithoutDigits | None = Field(default=None, min_length=1, max_length=50)
    city: TextWithoutDigits | None = Field(default=None, min_length=1, max_length=50)
    street: NonBlankText | None = Field(default=None, min_length=1, max_length=100)
    building: NonBlankText | None = Field(default=None, min_length=1, max_length=25)
    postal_code: NonBlankText | None = Field(default=None, min_length=1, max_length=6)


class WarehouseRead(BaseModel):
    """Данные сохранённого склада для ответа API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    country: str
    region: str
    city: str
    street: str
    building: str
    postal_code: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
