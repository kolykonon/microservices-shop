from app.utils.security import hash_password, verify_password

test_pwd = "TEST_PASSWORD"


def test_hash_password_is_not_plain():
    """Проверить, что хеш отличается от исходного пароля."""
    assert hash_password(test_pwd) != test_pwd


def test_correct_password_is_verified():
    """Проверить успешную проверку пароля по его хешу."""
    hashed = hash_password(test_pwd)
    assert verify_password(test_pwd, hashed)


def test_incorrect_password_is_not_verified():
    """Проверить отклонение пароля, которому не соответствует хеш."""
    hashed = hash_password("IncorrectPassword")
    assert not verify_password(test_pwd, hashed)


def test_same_password_gives_diff_hashes():
    """Проверить, что повторное хеширование пароля даёт разные хеши."""
    assert hash_password(test_pwd) != hash_password(test_pwd)
