from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.services.exceptions import (
    AlreadyExistsError,
    DomainError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    NotFoundError,
)

STATUS_CODES = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    AlreadyExistsError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    InvalidRefreshTokenError: status.HTTP_401_UNAUTHORIZED,
}


async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    """Преобразовать доменную ошибку в HTTP-ответ.

    Args:
        request: Запрос, при обработке которого возникла ошибка.
        exc: Доменная ошибка с сообщением для клиента.

    Returns:
        JSON-ответ с сообщением и HTTP-статусом для данного типа ошибки.
        Для типов без отдельного статуса используется 400.
    """
    status_code = STATUS_CODES.get(type(exc), status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=status_code, content={"detail": exc.message})


def register_exception_handlers(app: FastAPI) -> None:
    """Зарегистрировать обработчик доменных ошибок.

    Args:
        app: Приложение FastAPI, в котором нужно зарегистрировать обработчик.
    """
    app.add_exception_handler(DomainError, domain_error_handler)
