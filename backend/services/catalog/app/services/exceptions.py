from libs.exceptions import DomainError


class CategoryHasProductsError(DomainError):
    """Категория содержит товары и не может быть удалена."""
