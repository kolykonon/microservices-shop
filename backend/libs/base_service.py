from collections.abc import Sequence

from pydantic import BaseModel

from libs.base_repo import BaseRepo
from libs.exceptions import NotFoundError


class BaseService[
    ModelT,
    CreateT: BaseModel,
    UpdateT: BaseModel,
    ReadT: BaseModel,
]:
    """Выполнять CRUD-операции через репозиторий и возвращать схемы чтения.

    Attributes:
        read_schema: Класс схемы чтения, заданный в конкретном сервисе.
    """

    read_schema: type[ReadT]

    def __init__(self, repo: BaseRepo[ModelT]) -> None:
        """Создать сервис для работы с одним типом записей.

        Args:
            repo: Репозиторий, через который сервис читает и сохраняет записи.
        """
        self.repo = repo

    async def _get_or_raise(self, id: int) -> ModelT:
        """Загрузить модель для чтения, обновления или удаления.

        Args:
            id: Идентификатор записи.

        Returns:
            Модель, загруженная из репозитория.

        Raises:
            NotFoundError: Запись с указанным идентификатором отсутствует.
        """
        obj = await self.repo.get_by_id(id)
        if obj is None:
            raise NotFoundError(f"{self.repo.model.__name__} with id={id} not found")
        return obj

    async def get(self, id: int) -> ReadT:
        """Получить сведения о записи по идентификатору.

        Args:
            id: Идентификатор записи.

        Returns:
            Данные записи в схеме чтения.

        Raises:
            NotFoundError: Запись с указанным идентификатором отсутствует.
        """
        obj = await self._get_or_raise(id)
        return self.read_schema.model_validate(obj)

    async def get_list(
        self,
        offset: int = 0,
        limit: int = 100,
    ) -> Sequence[ReadT]:
        """Получить страницу записей в порядке идентификаторов.

        Args:
            offset: Количество записей, которые нужно пропустить.
            limit: Максимальное количество записей на странице.

        Returns:
            Записи выбранной страницы в схемах чтения.
        """
        objs = await self.repo.get_list(offset, limit)
        return [self.read_schema.model_validate(obj) for obj in objs]

    async def create(self, data: CreateT) -> ReadT:
        """Сохранить новую запись.

        Args:
            data: Данные для создания записи.

        Returns:
            Сохранённая запись в схеме чтения.
        """
        obj = await self.repo.create(data)
        return self.read_schema.model_validate(obj)

    async def update(self, id: int, data: UpdateT) -> ReadT:
        """Обновить переданные поля записи.

        Args:
            id: Идентификатор записи.
            data: Поля для обновления.

        Returns:
            Обновлённая запись в схеме чтения.

        Raises:
            NotFoundError: Запись с указанным идентификатором отсутствует.
        """
        obj = await self._get_or_raise(id)
        obj = await self.repo.update(obj, data)
        return self.read_schema.model_validate(obj)

    async def delete(self, id: int) -> None:
        """Удалить запись по идентификатору.

        Args:
            id: Идентификатор удаляемой записи.

        Raises:
            NotFoundError: Запись с указанным идентификатором отсутствует.
        """
        obj = await self._get_or_raise(id)
        await self.repo.delete(obj)
