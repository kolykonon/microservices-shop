from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUserDep
from app.schemas.product import (
    ProductCreate,
    ProductRead,
    ProductReadWithCategory,
    ProductUpdate,
)
from app.services.product_service import ProductServiceDep

router = APIRouter(prefix="/products", tags=["product"])


@router.get("/", response_model=list[ProductRead])
async def product_list(
    product_service: ProductServiceDep,
    category_id: int | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> Sequence[ProductRead]:
    """Получить страницу товаров каталога.

    Args:
        product_service: Сервис товаров.
        category_id: Идентификатор категории для фильтрации.
        offset: Количество товаров, которые нужно пропустить.
        limit: Максимальное количество товаров на странице.

    Returns:
        Товары выбранной страницы.

    Raises:
        NotFoundError: Указанная категория отсутствует.
    """
    return await product_service.get_list(offset, limit, category_id=category_id)


@router.get("/products-by-ids", response_model=list[ProductRead])
async def get_products_by_ids(
    product_service: ProductServiceDep, ids: Annotated[list[int], Query(...)]
) -> Sequence[ProductRead]:
    """Получить товары по списку идентификаторов.

    Args:
        product_service: Сервис товаров.
        ids: Идентификаторы товаров из параметров запроса.

    Returns:
        Сведения о найденных товарах.
    """
    return await product_service.get_by_ids(ids)


@router.get("/{product_id}", response_model=ProductReadWithCategory)
async def get_product(
    product_id: int,
    product_service: ProductServiceDep,
) -> ProductReadWithCategory:
    """Получить товар вместе с его категорией.

    Args:
        product_id: Идентификатор товара.
        product_service: Сервис товаров.

    Returns:
        Сведения о товаре и его категории.

    Raises:
        NotFoundError: Товар с указанным идентификатором отсутствует.
    """
    return await product_service.get_with_category(product_id)


@router.post("/", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    product_service: ProductServiceDep,
    _: CurrentUserDep,
) -> ProductRead:
    """Создать товар в каталоге.

    Args:
        data: Название, цена и категория нового товара.
        product_service: Сервис товаров.
        _: Данные пользователя из проверенного access-токена.

    Returns:
        Сохранённый товар.

    Raises:
        AlreadyExistsError: Товар с таким названием уже существует.
        NotFoundError: Указанная категория отсутствует.
    """
    return await product_service.create(data)


@router.patch("/{product_id}", response_model=ProductRead)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    product_service: ProductServiceDep,
    _: CurrentUserDep,
) -> ProductRead:
    """Обновить товар в каталоге.

    Args:
        product_id: Идентификатор товара.
        data: Поля для обновления.
        product_service: Сервис товаров.
        _: Данные пользователя из проверенного access-токена.

    Returns:
        Товар после сохранения изменений.

    Raises:
        NotFoundError: Товар или указанная категория отсутствует.
        AlreadyExistsError: Новое название уже занято другим товаром.
    """
    return await product_service.update(product_id, data)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    product_service: ProductServiceDep,
    _: CurrentUserDep,
) -> None:
    """Удалить товар из каталога.

    Args:
        product_id: Идентификатор удаляемого товара.
        product_service: Сервис товаров.
        _: Данные пользователя из проверенного access-токена.

    Raises:
        NotFoundError: Товар с указанным идентификатором отсутствует.
    """
    await product_service.delete(product_id)
