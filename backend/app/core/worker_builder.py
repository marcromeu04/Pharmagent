"""Worker Builder inspired by Maisa's configurator."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class WorkerConfiguration:
    """Structured representation of a configured worker."""

    analysis_type: str
    instructions: str
    input_variables: Dict[str, str]
    know_how: str
    output_format: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "analysis_type": self.analysis_type,
            "instructions": self.instructions,
            "input_variables": self.input_variables,
            "know_how": self.know_how,
            "output_format": self.output_format,
        }


class WorkerBuilder:
    """Minimal worker builder that simulates Maisa's configuration loop."""

    def __init__(self) -> None:
        self._questions_asked: list[str] = []

    def configure_worker(self, analysis_type: str, metadata: Dict[str, Any] | None = None) -> WorkerConfiguration:
        """Return a deterministic worker configuration for the requested analysis."""

        metadata = metadata or {}
        if analysis_type == "ae_processing":
            return self._build_ae_worker(metadata)
        return self._build_protocol_worker(metadata)

    def _build_protocol_worker(self, metadata: Dict[str, Any]) -> WorkerConfiguration:
        regulation = metadata.get("regulation", "21_CFR_50_25")
        instructions = (
            "1. Read clinical trial protocol PDF or provided text.\n"
            "2. Extract the informed consent section.\n"
            f"3. Check compliance with {regulation}.\n"
            "4. Generate a compliance report including violations and summary."
        )
        input_variables = {
            "protocol_pdf": "Path to the uploaded protocol document (optional when text provided)",
            "protocol_text": "Pre-extracted protocol text (optional shortcut)",
            "regulation": f"Regulation identifier to check (default {regulation})",
            "reviewer_email": "Email for escalation when critical issues are found",
        }
        know_how = (
            "- Informed consent sections often include the phrase 'Informed Consent' or are numbered as section 8.\n"
            "- FDA regulation 21 CFR 50.25 requires eight key disclosures.\n"
            "- Missing any required disclosure is considered a critical finding.\n"
            "- Provide concise reasoning for each compliance verdict."
        )
        output_format = (
            "{\"compliant\": bool, \"overall_score\": float, \"violations\": [ ... ], \"summary\": str}"
        )
        return WorkerConfiguration(
            analysis_type="protocol_review",
            instructions=instructions,
            input_variables=input_variables,
            know_how=know_how,
            output_format=output_format,
        )

    def _build_ae_worker(self, metadata: Dict[str, Any]) -> WorkerConfiguration:
        instructions = (
            "1. Parse adverse event report text.\n"
            "2. Extract patient, drug, and adverse event details.\n"
            "3. Assess causality using WHO-UMC heuristics.\n"
            "4. Determine expedited reporting requirements.\n"
            "5. Produce a structured AE report summarising findings."
        )
        input_variables = {
            "ae_report_text": "Free text adverse event narrative or structured payload",
            "drug_name": "Primary suspect drug name (optional)",
            "event_date": "Date the adverse event occurred (optional)",
        }
        know_how = (
            "- Temporal relationship between drug start and adverse event onset is a strong signal.\n"
            "- Known labelled adverse reactions increase causality confidence.\n"
            "- WHO-UMC scale maps to Certain, Probable, Possible, Unlikely, or Unassessable.\n"
            "- Expedited reporting is typically required for serious and unexpected events."
        )
        output_format = (
            "{\"ae_type\": str, \"causality\": str, \"causality_score\": float, \"reporting_required\": bool,"
            " \"reporting_deadline\": str, \"reasoning\": str}"
        )
        return WorkerConfiguration(
            analysis_type="ae_processing",
            instructions=instructions,
            input_variables=input_variables,
            know_how=know_how,
            output_format=output_format,
        )

    @property
    def questions_asked(self) -> list[str]:
        return list(self._questions_asked)
