from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from libs.mixins import TimeStampMixin


class StockItem(Base, TimeStampMixin):
    """Остаток одного SKU на конкретном складе.

    Attributes:
        id: Уникальный идентификатор складской позиции.
        warehouse_id: Идентификатор склада.
        sku_id: Идентификатор SKU в каталоге.
        quantity: Физический остаток с учётом зарезервированных единиц.
        reserved_quantity: Количество зарезервированных единиц.
        stock_version: Версия остатка для событий о его изменении.
        created_at: Время регистрации складской позиции.
        updated_at: Время последнего обновления записи.
    """

    __tablename__ = "stock_items"
    __table_args__ = (
        UniqueConstraint("warehouse_id", "sku_id", name="uq_stock_items_warehouse_sku"),
        CheckConstraint("quantity >= 0", name="ck_stock_items_quantity_nonnegative"),
        CheckConstraint(
            "reserved_quantity >= 0 AND reserved_quantity <= quantity",
            name="ck_stock_items_reserved_quantity_valid",
        ),
        CheckConstraint(
            "stock_version >= 0", name="ck_stock_items_stock_version_nonnegative"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    warehouse_id: Mapped[UUID] = mapped_column(ForeignKey("warehouses.id"))
    sku_id: Mapped[int] = mapped_column(index=True)
    quantity: Mapped[int] = mapped_column(server_default="0")
    reserved_quantity: Mapped[int] = mapped_column(server_default="0")
    stock_version: Mapped[int] = mapped_column(BigInteger, server_default="0")
