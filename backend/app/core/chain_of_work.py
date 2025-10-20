from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Dict, List, Optional

try:  # pragma: no cover - import guard
    from sqlalchemy.orm import Session
except ModuleNotFoundError:  # pragma: no cover
    from ..utils.sqlalchemy_stub import Session

from ..models.analysis import ChainStep


@dataclass
class ChainSummary:
    total_steps: int
    average_confidence: float


class ChainOfWork:
    """Audit trail manager capturing each step of an analysis."""

    def __init__(self, analysis_id: str, db_session: Session) -> None:
        self.analysis_id = analysis_id
        self.db = db_session
        self.steps: list[ChainStep] = []
        self.current_step = 0

    def add_step(
        self,
        action: str,
        input_data: Dict,
        reasoning: str,
        output_data: Dict,
        confidence: float,
        method_used: str,
        references: Optional[List[str]] = None,
        execution_time_ms: Optional[int] = None,
        tokens_used: Optional[int] = None,
        model_used: Optional[str] = None,
        code: Optional[str] = None,
    ) -> ChainStep:
        self.current_step += 1

        try:
            step = ChainStep(
                analysis_id=self.analysis_id,
                step_number=self.current_step,
                action=action,
                input_data=input_data,
                output_data=output_data,
                reasoning=reasoning,
                method_used=method_used,
                confidence=confidence,
                references=references or [],
                execution_time_ms=execution_time_ms,
                tokens_used=tokens_used,
                model_used=model_used,
                code=code,
            )
        except TypeError:
            step = SimpleNamespace(
                analysis_id=self.analysis_id,
                step_number=self.current_step,
                action=action,
                input_data=input_data,
                output_data=output_data,
                reasoning=reasoning,
                method_used=method_used,
                confidence=confidence,
                references=references or [],
                execution_time_ms=execution_time_ms,
                tokens_used=tokens_used,
                model_used=model_used,
                code=code,
            )
    ) -> ChainStep:
        self.current_step += 1

        step = ChainStep(
            analysis_id=self.analysis_id,
            step_number=self.current_step,
            action=action,
            input_data=input_data,
            output_data=output_data,
            reasoning=reasoning,
            method_used=method_used,
            confidence=confidence,
            references=references or [],
            execution_time_ms=execution_time_ms,
            tokens_used=tokens_used,
            model_used=model_used,
        )

        try:
            self.db.add(step)
            self.db.commit()
            self.db.refresh(step)
        except Exception:  # pragma: no cover - fallback when DB unavailable
            pass

        self.steps.append(step)
        return step

    def export_audit_trail(self) -> List[Dict]:
        return [
            {
                "step": s.step_number,
                "timestamp": getattr(s, "created_at", None).isoformat() if getattr(s, "created_at", None) else None,
                "action": s.action,
                "reasoning": s.reasoning,
                "method": s.method_used,
                "confidence": s.confidence,
                "input_summary": str(s.input_data)[:200] if s.input_data else None,
                "output_summary": str(s.output_data)[:200] if s.output_data else None,
                "references": getattr(s, "references", None),
                "execution_time_ms": getattr(s, "execution_time_ms", None),
                "code": getattr(s, "code", None),
            }
            for s in self.steps
        ]

    def get_summary(self) -> ChainSummary:
        if not self.steps:
            return ChainSummary(total_steps=0, average_confidence=0.0)

        avg_confidence = sum((step.confidence or 0.0) for step in self.steps) / len(self.steps)
        return ChainSummary(total_steps=len(self.steps), average_confidence=avg_confidence)
