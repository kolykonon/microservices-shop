import pytest
from pydantic import ValidationError

from app.schemas.warehouse import WarehouseCreate, WarehouseUpdate


@pytest.mark.parametrize("schema", [WarehouseCreate, WarehouseUpdate])
@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        ("name", "", "string_too_short"),
        ("name", "Склад ٢", "string_pattern_mismatch"),
        ("country", "Россия 2", "string_pattern_mismatch"),
        ("region", "Область 2", "string_pattern_mismatch"),
        ("city", "Город 2", "string_pattern_mismatch"),
        ("street", " \t", "string_pattern_mismatch"),
        ("building", " \t", "string_pattern_mismatch"),
        ("postal_code", " \t", "string_pattern_mismatch"),
        ("postal_code", "1234567", "string_too_long"),
        ("is_active", False, "extra_forbidden"),
    ],
)
def test_warehouse_input_constraints(
    schema: type[WarehouseCreate] | type[WarehouseUpdate],
    field: str,
    value: str | bool,
    error_type: str,
    warehouse_payload: dict[str, str],
) -> None:
    """Проверить общие ограничения создания и частичного обновления.

    Args:
        schema: Схема входных данных склада.
        field: Поле, которому передаётся недопустимое значение.
        value: Значение поля для проверки.
        error_type: Ожидаемый код ошибки Pydantic.
        warehouse_payload: Валидные данные склада для остальных полей.
    """
    with pytest.raises(ValidationError) as error:
        schema.model_validate({**warehouse_payload, field: value})

    [detail] = error.value.errors()
    assert detail["loc"] == (field,)
    assert detail["type"] == error_type


def test_warehouse_create_requires_address(warehouse_payload: dict[str, str]) -> None:
    """Проверить обязательность каждого компонента адреса при создании.

    Args:
        warehouse_payload: Название и обязательные компоненты адреса склада.
    """
    with pytest.raises(ValidationError) as error:
        WarehouseCreate.model_validate({"name": warehouse_payload["name"]})

    assert {detail["loc"] for detail in error.value.errors()} == {
        ("country",),
        ("region",),
        ("city",),
        ("street",),
        ("building",),
        ("postal_code",),
    }
    assert {detail["type"] for detail in error.value.errors()} == {"missing"}
