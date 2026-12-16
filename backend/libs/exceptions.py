class DomainError(Exception):
    """Базовая ошибка бизнес-операций."""


class NotFoundError(DomainError):
    """Запрошенная сущность отсутствует."""


class AlreadyExistsError(DomainError):
    """Сущность с указанными уникальными данными уже существует."""
