from __future__ import annotations

from datetime import datetime
from typing import Any

try:  # pragma: no cover - import guard
    from sqlalchemy import DateTime, func
    from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
except ModuleNotFoundError:  # pragma: no cover - fallback for environments without SQLAlchemy
    from ..utils.sqlalchemy_stub import (
        DateTime,
        DeclarativeBase,
        Mapped,
        func,
        mapped_column,
    )


class Base(DeclarativeBase):
    """Declarative base for SQLAlchemy models."""


class TimestampMixin:
    """Mixin providing created/updated timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


def as_dict(instance: Any) -> dict[str, Any]:
    """Utility helper for serializing SQLAlchemy models."""
    return {
        column.key: getattr(instance, column.key)
        for column in instance.__table__.columns  # type: ignore[attr-defined]
    }
