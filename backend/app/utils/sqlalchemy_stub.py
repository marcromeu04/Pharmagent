from __future__ import annotations

from typing import Any, Callable


class _Func:
    @staticmethod
    def now() -> None:
        return None


func = _Func()


class DateTime:
    def __init__(self, timezone: bool = False) -> None:
        self.timezone = timezone


class Float:
    pass


class Integer:
    pass


class String:
    def __init__(self, length: int | None = None) -> None:
        self.length = length


class JSONB(dict):
    pass


class UUID:
    def __init__(self, as_uuid: bool = False) -> None:
        self.as_uuid = as_uuid


class ForeignKey:
    def __init__(self, target: str, ondelete: str | None = None) -> None:
        self.target = target
        self.ondelete = ondelete


class DeclarativeBase:
    pass


class Mapped(Any):  # type: ignore[misc]
    pass


def mapped_column(*args: Any, **kwargs: Any) -> None:
    return None


def relationship(*args: Any, **kwargs: Any) -> None:
    return None


class Session:
    def add(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError("SQLAlchemy is required for database operations")

    def commit(self) -> None:
        raise NotImplementedError("SQLAlchemy is required for database operations")

    def refresh(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError("SQLAlchemy is required for database operations")

    def close(self) -> None:
        pass

    def rollback(self) -> None:
        pass


def create_engine(*args: Any, **kwargs: Any) -> Any:
    raise NotImplementedError("SQLAlchemy create_engine unavailable in stub")


def sessionmaker(*args: Any, **kwargs: Any) -> Callable[[], Session]:
    def _factory() -> Session:
        return Session()

    return _factory
