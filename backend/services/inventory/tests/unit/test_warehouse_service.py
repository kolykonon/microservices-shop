from typing import cast
from unittest.mock import NonCallableMagicMock, create_autospec
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.warehouse import Warehouse
from app.repositories.warehouse_repo import WarehouseRepo
from app.schemas.warehouse import WarehouseCreate, WarehouseUpdate
from app.services.errors import WarehouseUpdateEmpty
from app.services.warehouse_service import WarehouseService


@pytest.fixture
def repository() -> NonCallableMagicMock:
    """Вернуть заглушку репозитория складов с асинхронной сессией."""
    repo = create_autospec(WarehouseRepo, instance=True)
    repo.session = create_autospec(AsyncSession, instance=True)
    return repo


@pytest.mark.parametrize("update", [WarehouseUpdate(), WarehouseUpdate(name=None)])
async def test_empty_update_does_not_access_repository(
    repository: NonCallableMagicMock, update: WarehouseUpdate
) -> None:
    """Проверить, что PATCH без новых значений отклоняется до обращения к БД.

    Args:
        repository: Заглушка репозитория складов.
        update: Пустое обновление или обновление с явно переданным `None`.
    """
    service = WarehouseService(cast(WarehouseRepo, repository))

    with pytest.raises(WarehouseUpdateEmpty):
        await service.update_warehouse(uuid4(), update)

    repository.update_warehouse.assert_not_awaited()
    repository.session.commit.assert_not_awaited()
    repository.session.rollback.assert_not_awaited()


async def test_update_commits_only_provided_values(
    repository: NonCallableMagicMock,
) -> None:
    """Проверить передачу непустых полей в репозиторий и фиксацию записи.

    Args:
        repository: Заглушка репозитория складов.
    """
    service = WarehouseService(cast(WarehouseRepo, repository))
    warehouse_id = uuid4()
    updated = Warehouse(id=warehouse_id, name="Резервный склад")
    repository.update_warehouse.return_value = updated

    result = await service.update_warehouse(
        warehouse_id, WarehouseUpdate(name=updated.name, city=None)
    )

    assert result is updated
    repository.update_warehouse.assert_awaited_once_with(
        warehouse_id, name=updated.name
    )
    repository.session.commit.assert_awaited_once_with()
    repository.session.rollback.assert_not_awaited()


async def test_failed_commit_rolls_back(
    repository: NonCallableMagicMock, warehouse_payload: dict[str, str]
) -> None:
    """Проверить откат при ошибке фиксации и проброс исходного исключения.

    Args:
        repository: Заглушка репозитория складов.
        warehouse_payload: Валидные данные создаваемого склада.
    """
    service = WarehouseService(cast(WarehouseRepo, repository))
    commit_error = RuntimeError("Ошибка фиксации транзакции")
    repository.session.commit.side_effect = commit_error

    with pytest.raises(RuntimeError) as error:
        await service.create_warehouse(
            WarehouseCreate.model_validate(warehouse_payload)
        )

    assert error.value is commit_error
    repository.create_warehouse.assert_awaited_once_with(**warehouse_payload)
    repository.session.commit.assert_awaited_once_with()
    repository.session.rollback.assert_awaited_once_with()
