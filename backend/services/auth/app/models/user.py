from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from libs.mixins import IDMixin, TimeStampMixin


class UserModel(Base, IDMixin, TimeStampMixin):
    """Учётная запись с уникальным email и хешем пароля в PostgreSQL."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(),
        nullable=False,
    )
