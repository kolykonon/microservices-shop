class DomainError(Exception):
    """Базовая ошибка бизнес-операций сервиса авторизации."""

    def __init__(self, message: str):
        """Создать доменную ошибку с сообщением для API.

        Args:
            message: Текст, который API возвращает в поле `detail`.
        """
        self.message = message
        super().__init__(message)


class NotFoundError(DomainError):
    """Запрошенная сущность отсутствует."""

    pass


class AlreadyExistsError(DomainError):
    """Сущность с указанными уникальными данными уже существует."""

    pass


class InvalidCredentialsError(DomainError):
    """Email или пароль не прошли проверку при входе."""

    pass


class InvalidRefreshTokenError(DomainError):
    """Refresh-токен недействителен или недоступен для обмена."""

    pass
