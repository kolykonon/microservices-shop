from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.services.exceptions import EmptyCartError


async def empty_cart_handler(request: Request, exc: Exception) -> JSONResponse:
    """Преобразовать ошибку пустой корзины в HTTP-ответ.

    Args:
        request: Запрос на оформление заказа.
        exc: Ошибка с сообщением о пустой корзине.

    Returns:
        Ответ со статусом 400 и сообщением в поле `detail`.
    """
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Зарегистрировать обработчики доменных ошибок сервиса заказов.

    Args:
        app: Приложение FastAPI, обрабатывающее запросы к заказам.
    """
    app.add_exception_handler(EmptyCartError, empty_cart_handler)
