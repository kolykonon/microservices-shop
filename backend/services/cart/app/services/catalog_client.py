from typing import Annotated

from fastapi import Depends, Request
from httpx import AsyncClient

from app.schemas.cart import ProductRead


class CatalogClient:
    """Получает сведения о товарах по HTTP из сервиса каталога."""

    def __init__(
        self,
        client: AsyncClient,
    ) -> None:
        """Создать клиент каталога с заданным HTTP-клиентом.

        Args:
            client: Асинхронный HTTP-клиент с базовым URL каталога.
        """
        self.client: AsyncClient = client

    async def get_cart_product_list(self, ids: list[int]) -> list[ProductRead]:
        """Запросить сведения о нескольких товарах.

        Args:
            ids: Идентификаторы товаров для поиска в каталоге.

        Returns:
            Сведения о товарах, которые вернул каталог.

        Raises:
            HTTPError: Не удалось выполнить запрос или каталог вернул ошибку.
            ValidationError: Данные товара не соответствуют схеме.
        """
        result = await self.client.get(
            url="/products/products-by-ids",
            params={"ids": ids},
        )
        result.raise_for_status()
        result = result.json()
        return [ProductRead.model_validate(item) for item in result]

    async def get_product_by_id(self, product_id: int) -> ProductRead:
        """Получить сведения о товаре по идентификатору.

        Args:
            product_id: Идентификатор товара в каталоге.

        Returns:
            Сведения о запрошенном товаре.

        Raises:
            HTTPError: Не удалось выполнить запрос или каталог вернул ошибку.
            ValidationError: Данные товара не соответствуют схеме.
        """
        result = await self.client.get(url=f"/products/{product_id}")
        result.raise_for_status()
        result = result.json()
        return ProductRead.model_validate(result)


def get_catalog_client(request: Request) -> CatalogClient:
    """Создать клиент каталога для текущего запроса.

    Args:
        request: Запрос с доступом к общему HTTP-клиенту приложения.

    Returns:
        Клиент каталога, использующий общий HTTP-клиент приложения.
    """
    return CatalogClient(request.app.state.catalog_http_client)


CatalogClientDep = Annotated[
    CatalogClient,
    Depends(dependency=get_catalog_client),
]
