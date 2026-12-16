import re
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
)

PASSWORD_RULES = (
    (re.compile(r"[a-z]"), "Password must contain a lowercase letter"),
    (re.compile(r"[A-Z]"), "Password must contain an uppercase letter"),
    (re.compile(r"\d"), "Password must contain a digit"),
    (re.compile(r"[^\w\s]"), "Password must contain a special character"),
)


def check_password(password: str) -> str:
    """Проверить требования к символам пароля.

    Args:
        password: Пароль, в котором должны быть строчная и прописная латинские
            буквы, цифра и специальный символ. Пробельные символы запрещены.

    Returns:
        Пароль после успешной проверки.

    Raises:
        ValueError: Пароль содержит пробельный символ или ему не хватает символа
            из обязательной группы.
    """
    if any(ch.isspace() for ch in password):
        raise ValueError("Password must not contain whitespace")
    for pattern, message in PASSWORD_RULES:
        if not pattern.search(password):
            raise ValueError(message)
    return password


class UserCreate(BaseModel):
    """Данные регистрации пользователя с проверкой email и пароля."""

    email: EmailStr = Field(max_length=100)
    password: SecretStr = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: SecretStr) -> SecretStr:
        """Проверить состав пароля при регистрации.

        Args:
            v: Пароль в обёртке Pydantic для секретных строк.

        Returns:
            Исходный `SecretStr`, если проверка прошла успешно.

        Raises:
            ValueError: Пароль не соответствует требованиям к символам.
        """
        check_password(v.get_secret_value())
        return v


class UserCreateDB(BaseModel):
    """Email и хеш пароля для вставки записи пользователя в БД."""

    model_config = ConfigDict(from_attributes=True)

    email: str
    hashed_password: str


class UserUpdate(BaseModel):
    """Данные частичного обновления email или пароля пользователя."""

    email: EmailStr | None = Field(default=None, max_length=100)
    password: str | None = Field(default=None, min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str | None) -> str | None:
        """Проверить состав нового пароля, если он задан.

        Args:
            v: Новый пароль или `None`.

        Returns:
            Проверенный пароль или `None`, если передано `None`.

        Raises:
            ValueError: Пароль не соответствует требованиям к символам.
        """
        return None if v is None else check_password(v)


class UserUpdateDB(BaseModel):
    """Поля для частичного обновления email или хеша пароля в БД."""

    model_config = ConfigDict(from_attributes=True)

    email: str | None = None
    hashed_password: str | None = None


class UserRead(BaseModel):
    """Профиль пользователя с email и датами создания и обновления."""

    model_config = ConfigDict(from_attributes=True)

    email: str | None
    created_at: datetime
    updated_at: datetime
