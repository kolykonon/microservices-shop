class WarehouseDomainException(Exception):
    """Basic exception for warehouse domain errors."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class WarehouseNameAlreadyExists(WarehouseDomainException):
    """Exception that throws when warehouse with such name already exists."""

    pass


class WarehouseAdressAlreadyExists(WarehouseDomainException):
    """Exception that throws when warehouse with such adress already exists."""

    pass


class SQLAlchemyExceptionMapping:
    WAREHOUSE_NAME_UNIQUE_CONSTRAINT = "uq_warehouses_name"
    WAREHOUSE_ADRESS_CONSTRAINT = "uq_warehouses_adress"
