from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError

from app.services.errors import (
    WarehouseAddressAlreadyExists,
    WarehouseDomainException,
    WarehouseHasDependencies,
    WarehouseNameAlreadyExists,
    WarehouseNotFound,
    WarehouseUpdateEmpty,
)

STATUS_CODES: dict[type[Exception], int] = {
    WarehouseNotFound: status.HTTP_404_NOT_FOUND,
    WarehouseNameAlreadyExists: status.HTTP_409_CONFLICT,
    WarehouseAddressAlreadyExists: status.HTTP_409_CONFLICT,
    WarehouseHasDependencies: status.HTTP_409_CONFLICT,
}


async def warehouse_error_handler(request: Request, exc: Exception) -> Response:
    """Передать доменную ошибку стандартному обработчику FastAPI.

    Args:
        request: Запрос, при обработке которого возникла ошибка.
        exc: Доменная ошибка склада с сообщением для клиента.

    Returns:
        JSON-ответ с HTTP-статусом и деталями ошибки.
    """
    if isinstance(exc, WarehouseUpdateEmpty):
        validation_error = RequestValidationError(
            [{"loc": ("body",), "msg": str(exc), "type": "value_error"}]
        )
        return await request_validation_exception_handler(request, validation_error)

    http_error = HTTPException(
        status_code=STATUS_CODES.get(type(exc), status.HTTP_400_BAD_REQUEST),
        detail=str(exc),
    )
    return await http_exception_handler(request, http_error)


def register_exception_handlers(app: FastAPI) -> None:
    """Зарегистрировать обработчик доменных ошибок склада.

    Args:
        app: Приложение FastAPI, обрабатывающее запросы к складам.
    """
    app.add_exception_handler(WarehouseDomainException, warehouse_error_handler)
