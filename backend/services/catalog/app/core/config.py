from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_DIR = Path(__file__).resolve().parents[2]

BASE_DIR = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Загружает URL базы данных и путь к публичному ключу JWT."""

    model_config = SettingsConfigDict(
        case_sensitive=False,
        extra="ignore",
        env_file=SERVICE_DIR / ".env",
    )
    postgres_url: str

    jwt_public_key_path: Path = BASE_DIR / "keys" / "public.pem"


settings = Settings()  # type: ignore[call-arg]
