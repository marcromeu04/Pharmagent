from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator

try:  # pragma: no cover - import guard
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session, sessionmaker
except ModuleNotFoundError:  # pragma: no cover
    from ..utils.sqlalchemy_stub import Session, create_engine, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./buildr.db")

try:
    engine = create_engine(DATABASE_URL, future=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
except Exception:  # pragma: no cover - fallback when SQLAlchemy unavailable
    SessionLocal = sessionmaker()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
