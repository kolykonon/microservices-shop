from fastapi import FastAPI

from app.api.exception_handlers import register_exception_handlers
from app.api.v1.category import router as category_router
from app.api.v1.product import router as product_router

app: FastAPI = FastAPI()

register_exception_handlers(app)
app.include_router(router=category_router, prefix="/api/v1")
app.include_router(router=product_router, prefix="/api/v1")


@app.get(path="/health", response_model=None)
def health() -> dict[str, str]:
    """Вернуть состояние сервиса для проверки доступности.

    Returns:
        Состояние запущенного сервиса.
    """
    return {"status": "ok"}
