from __future__ import annotations

from typing import Any, Optional
from uuid import uuid4

try:  # pragma: no cover - import guard
    from sqlalchemy import Float, ForeignKey, Integer, String
    from sqlalchemy.dialects.postgresql import JSONB, UUID
    from sqlalchemy.orm import Mapped, mapped_column, relationship
except ModuleNotFoundError:  # pragma: no cover
    from ..utils.sqlalchemy_stub import (
        Float,
        ForeignKey,
        Integer,
        JSONB,
        Mapped,
        UUID,
        mapped_column,
        relationship,
        String,
    )

from .base import Base, TimestampMixin


class Analysis(TimestampMixin, Base):
    """SQLAlchemy model representing an analysis job."""

    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    input_files: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    input_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    config: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    results: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)
    user_id: Mapped[Optional[str]] = mapped_column(String(255))
    project_id: Mapped[Optional[str]] = mapped_column(String(255))

    chain_steps: Mapped[list["ChainStep"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", order_by="ChainStep.step_number"
    )


class ChainStep(TimestampMixin, Base):
    """SQLAlchemy model capturing each step in an analysis chain."""

    __tablename__ = "chain_steps"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    analysis_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    input_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    output_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    reasoning: Mapped[Optional[str]] = mapped_column(String)
    code: Mapped[Optional[str]] = mapped_column(String)
    method_used: Mapped[Optional[str]] = mapped_column(String(100))
    confidence: Mapped[Optional[float]] = mapped_column(Float)
    references: Mapped[Optional[list[str]]] = mapped_column(JSONB)
    execution_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer)
    model_used: Mapped[Optional[str]] = mapped_column(String(100))

    analysis: Mapped[Analysis] = relationship(back_populates="chain_steps")


class Document(TimestampMixin, Base):
    """SQLAlchemy model capturing uploaded documents."""

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100))
    raw_text: Mapped[Optional[str]] = mapped_column(String)
    structured_data: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    document_type: Mapped[Optional[str]] = mapped_column(String(50))
    metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    processed: Mapped[bool] = mapped_column(default=False)
    processing_error: Mapped[Optional[str]] = mapped_column(String)
