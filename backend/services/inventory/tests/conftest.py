import os

import pytest

# URL нужен при импорте приложения даже без локального файла `.env`.
os.environ.setdefault(
    "POSTGRES_URL", "postgresql+asyncpg://inventory@localhost/inventory"
)


@pytest.fixture
def warehouse_payload() -> dict[str, str]:
    """Вернуть валидное название склада и все компоненты его адреса."""
    return {
        "name": "Центральный склад",
        "country": "Россия",
        "region": "Московская область",
        "city": "Химки",
        "street": "1-я Лесная улица",
        "building": "12А",
        "postal_code": "141400",
    }
