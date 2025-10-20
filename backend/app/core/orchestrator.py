from __future__ import annotations

import asyncio
from typing import Dict

try:  # pragma: no cover
    from sqlalchemy.orm import Session
except ModuleNotFoundError:  # pragma: no cover
    from ..utils.sqlalchemy_stub import Session

from ..models.analysis import Analysis
from .chain_of_work import ChainOfWork
from .execution_engine import ExecutionEngine
from .reasoning_engine import ReasoningEngine


class AnalysisOrchestrator:
    """Coordinates reasoning, execution, and audit logging for an analysis."""

    def __init__(self, db_session: Session) -> None:
        self.db = db_session
        self.reasoning_engine = ReasoningEngine()
        self.execution_engine = ExecutionEngine()

    async def run_analysis(self, analysis_id: str) -> Dict:
        analysis = None
        try:
            analysis = self.db.query(Analysis).filter_by(id=analysis_id).first()
        except Exception:  # pragma: no cover - fallback when DB unavailable
            analysis = Analysis(id=analysis_id, type="protocol_review", status="pending")  # type: ignore

        if not analysis:
            raise ValueError(f"Analysis {analysis_id} not found")

        try:
            analysis.status = "processing"  # type: ignore[attr-defined]
            self.db.commit()
        except Exception:  # pragma: no cover
            pass

        chain = ChainOfWork(analysis_id, self.db)

        context: Dict = {
            "files": getattr(analysis, "input_files", []) or [],
            "analysis_type": getattr(analysis, "type", "protocol_review"),
            "metadata": getattr(analysis, "input_metadata", {}) or {},
        }

        analysis_outcome = "completed"

        try:
            plan = self.reasoning_engine.plan_analysis(
                analysis_type=getattr(analysis, "type", "protocol_review"),
                input_data={"files": getattr(analysis, "input_files", []), "metadata": getattr(analysis, "input_metadata", {})},
                chain=chain,
            )

            for step in plan:
                instructions = self.reasoning_engine.reason_about_step(
                    step=step,
                    previous_results=context,
                    chain=chain,
                )

                exec_result = self.execution_engine.execute_step(
                    step=instructions,
                    context=context,
                    chain=chain,
                )

                if not exec_result.get("success"):
                    evaluation = self.reasoning_engine.evaluate_result(
                        step_result=exec_result,
                        expected=step.get("expected_output", ""),
                        chain=chain,
                    )

                    if evaluation.get("recommendation") == "retry" and evaluation.get("retry_instructions"):
                        exec_result = self.execution_engine.execute_step(
                            step=evaluation["retry_instructions"],
                            context=context,
                            chain=chain,
                        )
                        if not exec_result.get("success"):
                            await self._escalate_to_human(analysis, step, exec_result, chain)
                            analysis_outcome = "pending_human_review"
                            break
                    elif evaluation.get("recommendation") == "escalate_human":
                        await self._escalate_to_human(analysis, step, exec_result, chain)
                        analysis_outcome = "pending_human_review"
                        break

                if exec_result.get("success"):
                    context[step["action"]] = exec_result.get("result")
                else:
                    if analysis_outcome == "completed":
                        analysis_outcome = "failed"
                    break

                await asyncio.sleep(0)

            if analysis_outcome != "completed":
                try:
                    analysis.status = analysis_outcome  # type: ignore[attr-defined]
                    self.db.commit()
                except Exception:  # pragma: no cover
                    pass
                return {"status": analysis_outcome, "results": {}, "chain_summary": chain.get_summary().__dict__}

            final_results = self.reasoning_engine.synthesize_results(
                all_results=context,
                chain=chain,
            )

            summary = chain.get_summary()
            try:
                analysis.results = final_results  # type: ignore[attr-defined]
                analysis.confidence_score = summary.average_confidence  # type: ignore[attr-defined]
                analysis.status = "completed"  # type: ignore[attr-defined]
                self.db.commit()
            except Exception:  # pragma: no cover
                pass

            return {"status": "completed", "results": final_results, "chain_summary": summary.__dict__}

        except Exception:
            chain.add_step(
                action="analysis_failed",
                input_data={},
                reasoning="Analysis failed with error",
                output_data={},
                confidence=0.0,
                method_used="error",
            )
            try:
                analysis.status = "failed"  # type: ignore[attr-defined]
                self.db.commit()
            except Exception:  # pragma: no cover
                pass
            raise

    async def _escalate_to_human(self, analysis: Analysis, step: Dict, result: Dict, chain: ChainOfWork) -> None:
        chain.add_step(
            action="escalate_human",
            input_data={"step": step, "result": result},
            reasoning="Escalated to human operator for review",
            output_data={},
            confidence=0.0,
            method_used="escalation",
        )
        try:
            analysis.status = "pending_human_review"  # type: ignore[attr-defined]
            self.db.commit()
        except Exception:  # pragma: no cover
            pass
