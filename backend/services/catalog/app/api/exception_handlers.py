from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.services.exceptions import CategoryHasProductsError
from libs.exceptions import AlreadyExistsError, DomainError, NotFoundError

STATUS_CODES: dict[type[Exception], int] = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    AlreadyExistsError: status.HTTP_409_CONFLICT,
    CategoryHasProductsError: status.HTTP_409_CONFLICT,
}


async def domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Преобразовать доменную ошибку каталога в HTTP-ответ.

    Args:
        request: Запрос, при обработке которого возникла ошибка.
        exc: Ошибка каталога с сообщением для клиента.

    Returns:
        JSON-ответ с полем `detail` и статусом для данного типа ошибки.
        Для типов без отдельного статуса используется 400.
    """
    status_code = STATUS_CODES.get(type(exc), status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


def register_exception_handlers(app: FastAPI) -> None:
    """Зарегистрировать обработчик доменных ошибок каталога.

    Args:
        app: Приложение FastAPI, обрабатывающее запросы к каталогу.
    """
    app.add_exception_handler(DomainError, domain_error_handler)
