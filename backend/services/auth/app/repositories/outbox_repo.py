from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import SessionDep
from app.models.outbox_message import OutboxMessage
from libs.events import Event


class OutboxRepo:
    """Управляет записями outbox в PostgreSQL."""

    def __init__(self, session: AsyncSession):
        """Создать репозиторий для заданной сессии.

        Args:
            session: Сессия SQLAlchemy для чтения и записи событий.
        """
        self.session = session

    def add(self, event: Event) -> OutboxMessage:
        """Добавить событие в сессию для последующей записи в outbox.

        Args:
            event: Событие с ключом маршрутизации и данными для публикации.

        Returns:
            Запись outbox, добавленная в текущую сессию.
        """
        message = OutboxMessage(
            event_type=event.routing_key,
            payload=event.model_dump(mode="json"),
        )
        self.session.add(message)
        return message

    async def get_unpublished(self, limit: int) -> Sequence[OutboxMessage]:
        """Выбрать неопубликованные записи с блокировкой до конца транзакции.

        Args:
            limit: Максимальное число записей в выборке.

        Returns:
            Записи в порядке возрастания идентификатора. Записи, заблокированные
            другими транзакциями, пропускаются.
        """
        query = (
            select(OutboxMessage)
            .where(OutboxMessage.published_at.is_(None))
            .order_by(OutboxMessage.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    def mark_published(self, message: OutboxMessage) -> None:
        """Установить текущее время UTC в качестве времени публикации.

        Args:
            message: Запись outbox, опубликованная в RabbitMQ.
        """
        message.published_at = datetime.now(UTC)


def get_outbox_repo(session: SessionDep) -> OutboxRepo:
    """Создать репозиторий outbox для текущего запроса.

    Args:
        session: Сессия SQLAlchemy из зависимостей запроса.

    Returns:
        Репозиторий outbox, использующий переданную сессию.
    """
    return OutboxRepo(session)


OutboxRepoDep = Annotated[OutboxRepo, Depends(get_outbox_repo)]
