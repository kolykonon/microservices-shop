import pwdlib

context = pwdlib.PasswordHash.recommended()

dummy_hash = context.hash("Dummy")


def hash_password(password: str) -> str:
    """Получить хеш пароля для хранения.

    Args:
        password: Пароль в открытом виде.

    Returns:
        Строка с хешем и параметрами, необходимыми для его проверки.
    """
    return context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверить введённый пароль по сохранённому хешу.

    Args:
        plain_password: Пароль в открытом виде.
        hashed_password: Сохранённый хеш пароля.

    Returns:
        `True`, если пароль соответствует хешу, иначе `False`.

    Raises:
        pwdlib.exceptions.UnknownHashError: Формат хеша не поддерживается.
    """
    return context.verify(plain_password, hashed_password)
