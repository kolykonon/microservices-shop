from fastapi import Request, status
from fastapi.responses import JSONResponse


async def cart_item_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    """Вернуть HTTP 404 для отсутствующей позиции корзины.

    Args:
        request: Запрос, при обработке которого возникла ошибка.
        exc: Ошибка об отсутствии товара, для которой зарегистрирован обработчик.

    Returns:
        JSON-ответ с пояснением в поле `detail`.
    """
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )
