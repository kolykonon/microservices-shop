class WarehouseDomainException(Exception):
    """Базовая доменная ошибка при работе со складами."""

    def __init__(self, message: str) -> None:
        """Создать исключение с описанием доменной ошибки.

        Args:
            message: Сообщение о причине ошибки.
        """
        self.message = message
        super().__init__(message)


class WarehouseNameAlreadyExists(WarehouseDomainException):
    """Название уже используется другим складом."""


class WarehouseAddressAlreadyExists(WarehouseDomainException):
    """По указанному адресу уже существует склад."""


class WarehouseNotFound(WarehouseDomainException):
    """Склад с указанным идентификатором отсутствует."""


class WarehouseUpdateEmpty(WarehouseDomainException):
    """Для обновления склада требуется хотя бы одно поле."""


class WarehouseHasDependencies(WarehouseDomainException):
    """Удалению склада препятствуют связанные складские записи."""
