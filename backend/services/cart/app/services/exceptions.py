class CartItemNotFoundError(Exception):
    """Позиция с указанным товаром отсутствует в корзине."""

    def __init__(self, product_id: int) -> None:
        """Создать ошибку для отсутствующей позиции.

        Args:
            product_id: Идентификатор товара, которого нет в корзине.
        """
        super().__init__(f"Product with id={product_id} not in cart")
