from libs.exceptions import DomainError


class EmptyCartError(DomainError):
    """Оформление заказа запрошено для пустой корзины."""
