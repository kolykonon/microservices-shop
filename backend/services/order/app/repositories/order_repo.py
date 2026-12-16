from collections.abc import Sequence
from datetime import datetime
from typing import Annotated, override

from fastapi import Depends
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload

from app.core.db import SessionDep
from app.models import Order
from libs.base_repo import BaseRepo


class OrderRepo(BaseRepo[Order]):
    """Сохраняет и загружает заказы с позициями из PostgreSQL."""

    model = Order

    async def create_order(self, order: Order) -> Order:
        """Сохранить заказ и его позиции в одной транзакции.

        Args:
            order: Новый заказ с заполненными позициями.

        Returns:
            Сохранённый заказ с загруженными датами и позициями.

        Raises:
            SQLAlchemyError: Не удалось сохранить заказ или загрузить его данные.
        """
        self.session.add(order)
        await self.session.commit()
        await self.session.refresh(order, ["created_at", "updated_at", "items"])
        return order

    @override
    async def get_list(
        self, offset: int | None = None, limit: int | None = None
    ) -> Sequence[Order]:
        """Получить заказы в порядке создания и идентификатора.

        Args:
            offset: Количество пропускаемых заказов, по умолчанию ноль.
            limit: Максимальное число заказов. При `None` лимит не применяется.

        Returns:
            Заказы с загруженными позициями.

        Raises:
            SQLAlchemyError: Не удалось прочитать заказы или их позиции.
        """
        query = text("""
            SELECT *
            FROM orders o
            ORDER BY o.created_at, o.id
            LIMIT :limit
            OFFSET :offset
            """)
        stmt = select(Order).from_statement(query).options(selectinload(Order.items))
        result = await self.session.execute(stmt, {"limit": limit, "offset": offset})
        return result.scalars().all()

    async def get_user_orders_between_dates(
        self, user_id: int, date_start: datetime, date_end: datetime
    ) -> Sequence[Order]:
        """Получить заказы пользователя за указанный период.

        Args:
            user_id: Идентификатор пользователя.
            date_start: Нижняя граница времени создания заказа, включительно.
            date_end: Верхняя граница времени создания заказа, включительно.

        Returns:
            Заказы с позициями, упорядоченные по времени создания.

        Raises:
            SQLAlchemyError: Не удалось прочитать заказы или их позиции.
        """
        query = text("""
            SELECT *
            FROM orders o
            WHERE o.user_id = :user_id AND
            o.created_at BETWEEN :date_start AND :date_end
            ORDER BY o.created_at
            """)
        stmt = select(Order).from_statement(query).options(selectinload(Order.items))
        result = await self.session.execute(
            stmt, {"date_start": date_start, "date_end": date_end, "user_id": user_id}
        )
        return result.scalars().all()


def get_order_repo(session: SessionDep) -> OrderRepo:
    """Создать репозиторий заказов для текущего запроса.

    Args:
        session: Сессия SQLAlchemy из зависимостей запроса.

    Returns:
        Репозиторий заказов, использующий переданную сессию.
    """
    return OrderRepo(session)


OrderRepoDep = Annotated[OrderRepo, Depends(get_order_repo)]
