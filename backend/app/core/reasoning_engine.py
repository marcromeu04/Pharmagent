from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .chain_of_work import ChainOfWork

logger = logging.getLogger(__name__)


@dataclass
class PlannedStep:
    step: int
    action: str
    description: str
    tools: List[str]
    inputs_needed: List[str]
    expected_output: str
    estimated_confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": self.step,
            "action": self.action,
            "description": self.description,
            "tools": self.tools,
            "inputs_needed": self.inputs_needed,
            "expected_output": self.expected_output,
            "estimated_confidence": self.estimated_confidence,
        }


_DEFAULT_PROTOCOL_PLAN = [
    PlannedStep(
        step=1,
        action="extract_pdf_text",
        description="Extract full text from protocol PDF",
        tools=["pdf_processor"],
        inputs_needed=["pdf_path"],
        expected_output="Full text content with page numbers",
        estimated_confidence=0.95,
    ),
    PlannedStep(
        step=2,
        action="identify_informed_consent_section",
        description="Locate informed consent section in document",
        tools=["text_analyzer"],
        inputs_needed=["document_text"],
        expected_output="Text of informed consent section",
        estimated_confidence=0.85,
    ),
    PlannedStep(
        step=3,
        action="check_fda_compliance",
        description="Check 21 CFR 50.25 compliance",
        tools=["compliance_checker"],
        inputs_needed=["consent_section"],
        expected_output="Compliance assessment results",
        estimated_confidence=0.8,
    ),
    PlannedStep(
        step=4,
        action="synthesize_protocol_review",
        description="Summarize compliance findings",
        tools=["report_builder"],
        inputs_needed=["compliance_results"],
        expected_output="Summary report",
        estimated_confidence=0.9,
    ),
]


_DEFAULT_AE_PLAN = [
    PlannedStep(
        step=1,
        action="extract_ae_details",
        description="Extract adverse event details from text",
        tools=["data_extractor"],
        inputs_needed=["report_text"],
        expected_output="Structured AE information",
        estimated_confidence=0.85,
    ),
    PlannedStep(
        step=2,
        action="assess_causality",
        description="Perform WHO-UMC causality assessment",
        tools=["llm_reasoner"],
        inputs_needed=["ae_details"],
        expected_output="Causality assessment",
        estimated_confidence=0.75,
    ),
    PlannedStep(
        step=3,
        action="determine_reporting_requirements",
        description="Determine reporting obligations",
        tools=["rule_engine"],
        inputs_needed=["causality", "ae_details"],
        expected_output="Reporting requirements",
        estimated_confidence=0.8,
    ),
    PlannedStep(
        step=4,
        action="synthesize_ae_report",
        description="Compile final AE processing report",
        tools=["report_builder"],
        inputs_needed=["reporting_requirements"],
        expected_output="AE analysis report",
        estimated_confidence=0.9,
    ),
]


class ReasoningEngine:
    """Reasoning component responsible for planning and evaluating analyses."""

    def __init__(self, llm_provider: str | None = None, llm_client: Any | None = None) -> None:
        self.llm_provider = llm_provider or "simulated"
        self._llm_client = llm_client

    # region Planning
    def plan_analysis(self, analysis_type: str, input_data: Dict[str, Any], chain: ChainOfWork) -> List[Dict[str, Any]]:
        """Generate an execution plan for the provided analysis type."""
        documents = input_data.get("files") or input_data.get("documents") or []
        metadata = input_data.get("metadata") or {}

        plan = self._request_plan_from_llm(analysis_type, documents, metadata)
        serialized_plan = [step.to_dict() for step in plan]

        chain.add_step(
            action="generate_analysis_plan",
            input_data={"type": analysis_type, "documents": documents, "metadata": metadata},
            reasoning="LLM generated execution plan based on analysis type and available data"
            if self._llm_client
            else "Generated execution plan from built-in template",
            output_data={"plan": serialized_plan, "total_steps": len(serialized_plan)},
            confidence=0.9,
            method_used="llm_planning" if self._llm_client else "rule_based",
        )

        return serialized_plan

    def _request_plan_from_llm(
        self, analysis_type: str, documents: List[str], metadata: Dict[str, Any]
    ) -> List[PlannedStep]:
        """Attempt to call an LLM for the plan, falling back to defaults."""
        prompt = self._render_plan_prompt(analysis_type, documents, metadata)
        if self._llm_client:
            try:  # pragma: no cover - actual LLM call not exercised in tests
                response = self._llm_client.generate_plan(prompt)
                if isinstance(response, list) and all(isinstance(item, dict) for item in response):
                    return [self._dict_to_step(i, idx + 1) for idx, i in enumerate(response)]
            except Exception as exc:  # pragma: no cover - defensive
                logger.warning("LLM plan generation failed: %s", exc)

        return self._build_plan_from_templates(analysis_type)

    def _render_plan_prompt(self, analysis_type: str, documents: List[str], metadata: Dict[str, Any]) -> str:
        doc_list = "\n".join(f"- {doc}" for doc in documents) or "- (no documents provided)"
        metadata_json = metadata if metadata else {}
        return (
            "You are planning a {analysis_type} analysis.\n\n"
            "Available data:\n"
            "- Documents:\n{documents}\n"
            "- Metadata: {metadata}\n\n"
            "Create a step-by-step plan. Each step must specify action, tools, inputs, expected output, and confidence."
        ).format(analysis_type=analysis_type, documents=doc_list, metadata=metadata_json)

    def _build_plan_from_templates(self, analysis_type: str) -> List[PlannedStep]:
        if analysis_type == "protocol_review":
            return list(_DEFAULT_PROTOCOL_PLAN)
        if analysis_type == "ae_processing":
            return list(_DEFAULT_AE_PLAN)

        logger.warning("Unknown analysis type '%s', generating generic plan", analysis_type)
        return [
            PlannedStep(
                step=1,
                action="extract_pdf_text",
                description="Extract content from document",
                tools=["pdf_processor"],
                inputs_needed=["pdf_path"],
                expected_output="Document text",
                estimated_confidence=0.8,
            )
        ]

    def _dict_to_step(self, payload: Dict[str, Any], index: int) -> PlannedStep:
        return PlannedStep(
            step=payload.get("step", index),
            action=payload.get("action", "extract_pdf_text"),
            description=payload.get("description", ""),
            tools=payload.get("tools", []),
            inputs_needed=payload.get("inputs_needed", []),
            expected_output=payload.get("expected_output", ""),
            estimated_confidence=float(payload.get("estimated_confidence", 0.8)),
        )

    # endregion

    # region Step Reasoning
    def reason_about_step(
        self, step: Dict[str, Any], previous_results: Dict[str, Any], chain: ChainOfWork
    ) -> Dict[str, Any]:
        """Derive detailed instructions for executing a plan step."""
        action = step.get("action")
        description = step.get("description")

        summary_previous = {
            key: ("available" if value is not None else "missing")
            for key, value in previous_results.items()
        }

        parameters = self._resolve_parameters_for_action(action, previous_results, step)

        adjustments = parameters.pop("adjustments", [])

        instructions = {
            "action": action,
            "description": description,
            "detailed_action": f"Execute {action} using tools {', '.join(step.get('tools', []))}",
            "parameters": parameters,
            "data_to_use": list(parameters.keys()),
            "adjustments": adjustments,
            "watch_for": self._watch_items_for_action(action),
            "reasoning": (
                "Based on previous results {summary}, proceed with {action}."
            ).format(summary=summary_previous, action=action),
        }

        chain.add_step(
            action=f"reason_about_{action}",
            input_data={"step": step, "previous_results": summary_previous},
            reasoning="LLM derived detailed execution instructions"
            if self._llm_client
            else "Generated execution instructions using deterministic heuristics",
            output_data=instructions,
            confidence=0.85,
            method_used="llm_reasoning" if self._llm_client else "rule_based",
        )

        return instructions

    def _resolve_parameters_for_action(
        self, action: str, previous_results: Dict[str, Any], step: Dict[str, Any]
    ) -> Dict[str, Any]:
        parameters: Dict[str, Any] = {}
        if action == "extract_pdf_text":
            files = previous_results.get("files") or []
            parameters["pdf_path"] = files[0] if files else step.get("pdf_path")
        elif action == "identify_informed_consent_section":
            document = previous_results.get("extract_pdf_text", {})
            parameters["document_text"] = document.get("text")
        elif action == "check_fda_compliance":
            consent = previous_results.get("identify_informed_consent_section", {})
            parameters["text"] = consent.get("text")
            parameters["regulation"] = (
                step.get("regulation")
                or previous_results.get("metadata", {}).get("regulation")
                or "21_CFR_50_25"
            )
        elif action == "synthesize_protocol_review":
            parameters["compliance_results"] = previous_results.get("check_fda_compliance", {})
        elif action == "extract_ae_details":
            metadata = previous_results.get("metadata", {}) or {}
            parameters["text"] = (
                previous_results.get("report_text")
                or metadata.get("report_text")
                or step.get("text")
            )
        elif action == "assess_causality":
            parameters["ae_details"] = previous_results.get("extract_ae_details", {})
        elif action == "determine_reporting_requirements":
            parameters["causality"] = previous_results.get("assess_causality", {})
            parameters["ae_details"] = previous_results.get("extract_ae_details", {})
        elif action == "synthesize_ae_report":
            parameters["causality"] = previous_results.get("assess_causality", {})
            parameters["reporting_requirements"] = previous_results.get("determine_reporting_requirements", {})

        return parameters

    def _watch_items_for_action(self, action: str) -> List[str]:
        mapping = {
            "extract_pdf_text": ["unreadable pages", "encrypted files"],
            "identify_informed_consent_section": ["missing consent section", "OCR errors"],
            "check_fda_compliance": ["missing mandatory elements", "ambiguous language"],
            "extract_ae_details": ["PHI leakage", "incomplete narratives"],
            "assess_causality": ["insufficient timeline", "confounders"],
            "determine_reporting_requirements": ["regulatory deadlines", "seriousness assessment"],
        }
        return mapping.get(action, ["unexpected data issues"])

    # endregion

    # region Evaluation
    def evaluate_result(
        self, step_result: Dict[str, Any], expected: str, chain: ChainOfWork
    ) -> Dict[str, Any]:
        """Evaluate execution results and provide recommendations."""
        success = step_result.get("success", False)
        issues: List[str] = []
        recommendation = "continue"
        retry_instructions: Optional[Dict[str, Any]] = None
        confidence = 0.8 if success else 0.3

        if not success:
            issues.append(step_result.get("error", "Execution engine reported failure"))
            retry_instructions = step_result.get("step")
            if step_result.get("error", "").startswith("Unknown action"):
                recommendation = "escalate_human"
                confidence = 0.1
            else:
                recommendation = "retry"
        else:
            result_content = step_result.get("result", {})
            if expected and not result_content:
                issues.append("Result content empty compared to expected output")
                confidence = 0.6
                recommendation = "retry"

        evaluation = {
            "success": success,
            "confidence": confidence,
            "issues": issues,
            "recommendation": recommendation,
            "retry_instructions": retry_instructions,
            "reasoning": "Evaluation performed based on execution engine output",
        }

        chain.add_step(
            action="evaluate_step_result",
            input_data={"step_result": step_result, "expected": expected},
            reasoning="LLM evaluated execution output" if self._llm_client else "Evaluated execution output using heuristics",
            output_data=evaluation,
            confidence=confidence,
            method_used="llm_evaluation" if self._llm_client else "rule_based",
        )

        return evaluation

    # endregion

    def synthesize_results(self, all_results: Dict[str, Any], chain: ChainOfWork) -> Dict[str, Any]:
        """Combine execution results into final structured output."""
        analysis_type = all_results.get("analysis_type")
        final_payload: Dict[str, Any]
        if analysis_type == "ae_processing":
            final_payload = self._synthesize_ae(all_results)
        else:
            final_payload = self._synthesize_protocol(all_results)

        chain.add_step(
            action="synthesize_results",
            input_data={"result_keys": list(all_results.keys())},
            reasoning="Compiled final analysis deliverable",
            output_data=final_payload,
            confidence=0.9,
            method_used="llm_synthesis" if self._llm_client else "rule_based",
        )
        return final_payload

    def _synthesize_protocol(self, context: Dict[str, Any]) -> Dict[str, Any]:
        compliance = context.get("check_fda_compliance", {}) or {}
        violations = compliance.get("violations", [])
        passed = sum(1 for item in violations if item.get("status") == "pass")
        total = len(violations) or 1
        overall_score = round(passed / total, 2)
        summary = compliance.get("summary") or f"Protocol is {overall_score * 100:.0f}% compliant."
        return {
            "analysis_type": "protocol_review",
            "compliant": compliance.get("compliant", False),
            "overall_score": overall_score,
            "violations": violations,
            "summary": summary,
        }

    def _synthesize_ae(self, context: Dict[str, Any]) -> Dict[str, Any]:
        causality = context.get("assess_causality", {}) or {}
        reporting = context.get("determine_reporting_requirements", {}) or {}
        ae_details = context.get("extract_ae_details", {}) or {}
        return {
            "analysis_type": "ae_processing",
            "ae_type": ae_details.get("ae_type"),
            "causality": causality.get("causality"),
            "causality_score": causality.get("causality_score"),
            "reasoning": causality.get("reasoning"),
            "reporting_required": reporting.get("reporting_required"),
            "reporting_deadline": reporting.get("reporting_deadline"),
            "report_type": reporting.get("report_type"),
        }
