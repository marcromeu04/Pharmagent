"""Checker that validates KPU executions."""
from __future__ import annotations

from typing import Dict, Iterable, List

from .worker_builder import WorkerConfiguration


class Checker:
    """Lightweight validator that inspects execution output and chain history."""

    def validate_execution(
        self,
        chain_steps: Iterable,
        worker_config: WorkerConfiguration,
        final_result: Dict[str, object] | None,
    ) -> Dict[str, object]:
        issues: List[str] = []
        final_result = final_result or {}

        if not any(getattr(step, "code", None) for step in chain_steps):
            issues.append("No executable code was logged in the chain of work.")

        if worker_config.analysis_type == "protocol_review":
            required_fields = {"compliant", "overall_score", "violations", "summary"}
        else:
            required_fields = {"ae_type", "causality", "causality_score", "reporting_required"}

        missing = sorted(required_fields - final_result.keys())
        if missing:
            issues.append(f"Missing fields in final result: {', '.join(missing)}")

        confidence = max(0.0, 0.95 - 0.2 * len(issues))
        recommendation = "approve" if not issues else "human_review"

        reasoning = (
            "Execution produced complete structured output." if not issues else "; ".join(issues)
        )

        return {
            "valid": not issues,
            "confidence": round(confidence, 2),
            "issues": issues,
            "recommendation": recommendation,
            "reasoning": reasoning,
        }
