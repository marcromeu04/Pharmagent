from __future__ import annotations

import time
from typing import Dict

from .chain_of_work import ChainOfWork
from ..services.compliance_checker import ComplianceChecker
from ..services.data_extractor import DataExtractor
from ..services.pdf_processor import PDFProcessor


class ExecutionEngine:
    """Executes concrete actions requested by the reasoning engine."""

    def __init__(self) -> None:
        self.pdf_processor = PDFProcessor()
        self.compliance_checker = ComplianceChecker()
        self.data_extractor = DataExtractor()

    def execute_step(self, step: Dict, context: Dict, chain: ChainOfWork) -> Dict:
        """Router delegating execution to appropriate tools."""
        action = step.get("action")
        if step.get("parameters") is not None:
            parameters = step["parameters"]
        else:
            parameters = {
                key: value
                for key, value in step.items()
                if key
                not in {
                    "action",
                    "description",
                    "detailed_action",
                    "reasoning",
                    "watch_for",
                    "data_to_use",
                    "adjustments",
                }
            }

        chain.add_step(
            action=f"execute_{action}",
            input_data={"step": step},
            reasoning=f"Starting execution of {action}",
            output_data={},
            confidence=1.0,
            method_used="execution_start",
        )

        start_time = time.time()

        try:
            result = self._route_action(action, parameters, context)
            execution_time = int((time.time() - start_time) * 1000)

            chain.add_step(
                action=f"executed_{action}",
                input_data=step,
                reasoning=f"Successfully executed {action}",
                output_data=result,
                confidence=result.get("confidence", 0.9),
                method_used="execution_success",
                execution_time_ms=execution_time,
            )

            return {"success": True, "result": result}

        except Exception as exc:  # pragma: no cover - defensive
            execution_time = int((time.time() - start_time) * 1000)
            chain.add_step(
                action=f"execution_failed_{action}",
                input_data=step,
                reasoning=f"Execution failed: {exc}",
                output_data={"error": str(exc)},
                confidence=0.0,
                method_used="execution_failed",
                execution_time_ms=execution_time,
            )
            return {"success": False, "error": str(exc), "step": step}

    def _route_action(self, action: str, parameters: Dict, context: Dict) -> Dict:
        if action == "extract_pdf_text":
            pdf_path = parameters.get("pdf_path") or self._resolve_pdf_path(context)
            if not pdf_path:
                raise ValueError("PDF path not provided for extraction")
            return self.pdf_processor.extract_text(pdf_path)

        if action == "check_fda_compliance":
            text = (
                parameters.get("text")
                or context.get("identify_informed_consent_section", {}).get("text")
                or context.get("document_text")
            )
            regulation = parameters.get("regulation", "21_CFR_50_25")
            if not text:
                raise ValueError("No text available for compliance check")
            return self.compliance_checker.check_compliance(text=text, regulation=regulation)

        if action == "extract_adverse_events":
            text = context.get("document_text") or parameters.get("text")
            if not text:
                raise ValueError("No text available for AE extraction")
            return self.data_extractor.extract(text, {"adverse_events": "array"})

        if action == "compare_prices":
            values = parameters.get("values") or context.get("prices", [])
            if not isinstance(values, list) or not values:
                raise ValueError("Price comparison requires a list of values")
            minimum = min(values)
            maximum = max(values)
            average = sum(values) / len(values)
            return {"min": minimum, "max": maximum, "average": average, "confidence": 0.9}

        if action == "identify_informed_consent_section":
            document = context.get("extract_pdf_text") or {}
            text = document.get("text", "")
            section = self._extract_section(text, "informed consent")
            return {"text": section, "confidence": 0.8}

        if action == "synthesize_protocol_review":
            compliance = context.get("check_fda_compliance", {})
            summary = {
                "compliant": compliance.get("compliant", False),
                "violations": compliance.get("violations", []),
                "summary": compliance.get("summary"),
                "confidence": 0.9,
            }
            return summary

        if action == "extract_ae_details":
            text = context.get("report_text") or parameters.get("text", "")
            schema = {
                "patient_info": "object",
                "drug_info": "object",
                "ae_type": "string",
                "onset_date": "string",
            }
            return self.data_extractor.extract(text, schema)

        if action == "assess_causality":
            details = context.get("extract_ae_details", {})
            score = 0.78
            classification = "Probable" if score >= 0.75 else "Possible"
            return {
                "causality": classification,
                "causality_score": score,
                "reasoning": "Simulated causality assessment",
                "confidence": 0.8,
            }

        if action == "determine_reporting_requirements":
            causality = parameters.get("causality") or context.get("assess_causality", {})
            reporting_required = causality.get("causality") in {"Probable", "Certain"}
            return {
                "reporting_required": reporting_required,
                "reporting_deadline": parameters.get("reporting_deadline", "2025-11-05"),
                "report_type": "15-day expedited" if reporting_required else "standard",
                "confidence": 0.75,
            }

        if action == "synthesize_ae_report":
            requirements = parameters.get("reporting_requirements") or context.get(
                "determine_reporting_requirements", {}
            )
            causality = parameters.get("causality") or context.get("assess_causality", {})
            return {
                "ae_type": context.get("extract_ae_details", {}).get("ae_type"),
                "causality": causality.get("causality"),
                "causality_score": causality.get("causality_score"),
                "reasoning": causality.get("reasoning"),
                "reporting_required": requirements.get("reporting_required"),
                "reporting_deadline": requirements.get("reporting_deadline"),
                "report_type": requirements.get("report_type"),
                "confidence": 0.85,
            }

        raise ValueError(f"Unknown action: {action}")

    def _resolve_pdf_path(self, context: Dict) -> str | None:
        pdf_data = context.get("files")
        if isinstance(pdf_data, list) and pdf_data:
            return pdf_data[0]
        return None

    def _extract_section(self, text: str, keyword: str) -> str:
        lowered = text.lower()
        if keyword not in lowered:
            return ""
        index = lowered.index(keyword)
        return text[index : index + 500]
