from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUserDep
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.services.category_service import CategoryServiceDep

router = APIRouter(prefix="/category", tags=["category"])


@router.get("/", response_model=list[CategoryRead])
async def category_list(
    category_service: CategoryServiceDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> Sequence[CategoryRead]:
    """Получить страницу категорий каталога.

    Args:
        category_service: Сервис категорий.
        offset: Количество категорий, которые нужно пропустить.
        limit: Максимальное количество категорий на странице.

    Returns:
        Категории выбранной страницы.
    """
    return await category_service.get_list(offset, limit)


@router.get("/{category_id}", response_model=CategoryRead)
async def get_category(
    category_id: int,
    category_service: CategoryServiceDep,
) -> CategoryRead:
    """Получить категорию по идентификатору.

    Args:
        category_id: Идентификатор категории.
        category_service: Сервис категорий.

    Returns:
        Сведения о категории.

    Raises:
        NotFoundError: Категория с указанным идентификатором отсутствует.
    """
    return await category_service.get(category_id)


@router.post("/", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: CategoryCreate,
    category_service: CategoryServiceDep,
    _: CurrentUserDep,
) -> CategoryRead:
    """Создать категорию каталога.

    Args:
        data: Название новой категории.
        category_service: Сервис категорий.
        _: Данные пользователя из проверенного access-токена.

    Returns:
        Сохранённая категория.

    Raises:
        AlreadyExistsError: Категория с таким названием уже существует.
    """
    return await category_service.create(data)


@router.patch("/{category_id}", response_model=CategoryRead)
async def update_category(
    category_id: int,
    data: CategoryUpdate,
    category_service: CategoryServiceDep,
    _: CurrentUserDep,
) -> CategoryRead:
    """Обновить категорию каталога.

    Args:
        category_id: Идентификатор категории.
        data: Поля для обновления.
        category_service: Сервис категорий.
        _: Данные пользователя из проверенного access-токена.

    Returns:
        Категория после сохранения изменений.

    Raises:
        NotFoundError: Категория с указанным идентификатором отсутствует.
        AlreadyExistsError: Новое название уже занято другой категорией.
    """
    return await category_service.update(category_id, data)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    category_service: CategoryServiceDep,
    _: CurrentUserDep,
) -> None:
    """Удалить категорию каталога.

    Args:
        category_id: Идентификатор удаляемой категории.
        category_service: Сервис категорий.
        _: Данные пользователя из проверенного access-токена.

    Raises:
        NotFoundError: Категория с указанным идентификатором отсутствует.
        CategoryHasProductsError: К категории привязан хотя бы один товар.
    """
    await category_service.delete(category_id)
