from __future__ import annotations

import asyncio
from typing import Dict

try:  # pragma: no cover
    from sqlalchemy.orm import Session
except ModuleNotFoundError:  # pragma: no cover
    from ..utils.sqlalchemy_stub import Session

from ..models.analysis import Analysis
from .chain_of_work import ChainOfWork
from .checker import Checker
from .kpu import KPU
from .worker_builder import WorkerBuilder
from .execution_engine import ExecutionEngine
from .reasoning_engine import ReasoningEngine


class AnalysisOrchestrator:
    """Coordinates reasoning, execution, and audit logging for an analysis."""

    def __init__(self, db_session: Session) -> None:
        self.db = db_session
        self.worker_builder = WorkerBuilder()
        self.checker = Checker()
        self._code_cache: Dict[str, list] = {}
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

        input_metadata = getattr(analysis, "input_metadata", {}) or {}
        worker_config = self.worker_builder.configure_worker(
            getattr(analysis, "type", "protocol_review"), input_metadata
        )

        chain.add_step(
            action="worker_configuration",
            input_data={"analysis_type": worker_config.analysis_type, "metadata": input_metadata},
            reasoning="WorkerBuilder generated a deterministic worker configuration",
            output_data=worker_config.to_dict(),
            confidence=0.95,
            method_used="worker_builder",
        )

        kpu = KPU(worker_config, code_cache=self._code_cache)

        try:
            context = kpu.execute(
                {
                    "protocol_pdf": (getattr(analysis, "input_files", []) or [None])[0],
                    "protocol_text": input_metadata.get("protocol_text"),
                    "regulation": input_metadata.get("regulation", "21_CFR_50_25"),
                    "reviewer_email": input_metadata.get("reviewer_email"),
                    "ae_report_text": input_metadata.get("ae_report_text"),
                    "drug_name": input_metadata.get("drug_name"),
                    "event_date": input_metadata.get("event_date"),
                },
                chain,
            )

            final_result = context.get("final_result", {})
            evaluation = self.checker.validate_execution(chain.steps, worker_config, final_result)

            chain.add_step(
                action="checker_validation",
                input_data={"final_result": final_result},
                reasoning=evaluation["reasoning"],
                output_data=evaluation,
                confidence=evaluation.get("confidence", 0.0),
                method_used="checker",
            )

            summary = chain.get_summary()
            status = "completed" if evaluation.get("recommendation") == "approve" else "pending_human_review"

            try:
                analysis.results = final_result  # type: ignore[attr-defined]
                analysis.confidence_score = evaluation.get("confidence")  # type: ignore[attr-defined]
                analysis.status = status  # type: ignore[attr-defined]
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

            return {"status": status, "results": final_result, "chain_summary": summary.__dict__}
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
