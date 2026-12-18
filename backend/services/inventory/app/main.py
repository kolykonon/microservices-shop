from fastapi import FastAPI

from app.api.exc_mapping import register_exception_handlers
from app.api.v1.warehouses import router as warehouses_router

app = FastAPI()
app.include_router(warehouses_router, prefix="/api/v1")
register_exception_handlers(app)


@app.get("/health")
async def health() -> dict[str, str]:
    """Проверить доступность приложения.

    Returns:
        Статус работающего приложения.
    """
    return {"status": "ok"}
