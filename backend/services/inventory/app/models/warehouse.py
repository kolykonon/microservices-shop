from uuid import UUID

from sqlalchemy import Boolean, String, UniqueConstraint, Uuid, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from libs.mixins import TimeStampMixin


class Warehouse(Base, TimeStampMixin):
    """Склад с уникальным названием и структурированным адресом.

    Attributes:
        id: Уникальный идентификатор склада.
        name: Название склада.
        country: Страна.
        region: Регион.
        city: Город.
        street: Улица.
        building: Номер здания.
        postal_code: Почтовый индекс.
        is_active: Признак активности склада.
        created_at: Время создания записи.
        updated_at: Время последнего обновления записи.
    """

    __tablename__ = "warehouses"

    __table_args__ = (
        UniqueConstraint("name", name="uq_warehouses_name"),
        UniqueConstraint(
            "country",
            "region",
            "city",
            "street",
            "building",
            name="uq_warehouses_address",  # ограничение на весь составной адресс
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(30), nullable=False)
    region: Mapped[str] = mapped_column(String(50), nullable=False)
    city: Mapped[str] = mapped_column(String(50))
    street: Mapped[str] = mapped_column(String(100), nullable=False)
    building: Mapped[str] = mapped_column(String(25), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(6), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=true(),
    )
