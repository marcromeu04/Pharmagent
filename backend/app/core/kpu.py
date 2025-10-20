"""Simplified Knowledge Processing Unit inspired by Maisa."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

from .chain_of_work import ChainOfWork
from .worker_builder import WorkerConfiguration


@dataclass(frozen=True)
class GeneratedCodeStep:
    """Represents a single unit of generated code and its intent."""

    name: str
    description: str
    code: str


class KPU:
    """Generates and executes small Python snippets step-by-step."""

    def __init__(self, worker_config: WorkerConfiguration, code_cache: Optional[Dict[str, List[GeneratedCodeStep]]] = None) -> None:
        self.worker_config = worker_config
        self._code_cache = code_cache if code_cache is not None else {}
        self.context: Dict[str, Any] = {}

    def execute(self, input_data: Dict[str, Any], chain: ChainOfWork) -> Dict[str, Any]:
        """Execute the worker program by replaying cached code or generating new snippets."""

        self.context = {"input_data": input_data}
        cache_key = self._build_cache_key(input_data)
        steps = self._code_cache.get(cache_key)
        reused_code = steps is not None
        if steps is None:
            steps = list(self._build_steps())
            self._code_cache[cache_key] = steps

        for index, step in enumerate(steps, start=1):
            method_used = "code_reuse" if reused_code else "code_generation"
            chain.add_step(
                action=f"generate_code_step_{index}",
                input_data={"context_keys": list(self.context.keys())},
                reasoning=step.description,
                output_data={"code": step.code},
                confidence=0.95 if not reused_code else 0.99,
                method_used=method_used,
                code=step.code,
            )

            sandbox_globals = {"__builtins__": __builtins__, "context": self.context, "json": json}
            try:
                exec(step.code, sandbox_globals)
            except Exception as exc:  # pragma: no cover - defensive failure capture
                chain.add_step(
                    action=f"execute_step_{index}_failed",
                    input_data={"code": step.code},
                    reasoning=f"Execution failed with error: {exc}",
                    output_data={"error": str(exc)},
                    confidence=0.0,
                    method_used="code_execution_failed",
                    code=step.code,
                )
                raise

            result = sandbox_globals.get("result")
            self.context[step.name] = result
            if step.name.startswith("finalize_"):
                self.context["final_result"] = result

            chain.add_step(
                action=f"execute_step_{index}",
                input_data={"code": step.code},
                reasoning="Executed generated code snippet",
                output_data=result,
                confidence=0.9,
                method_used="code_execution",
                code=step.code,
            )

        if "final_result" not in self.context:
            self.context["final_result"] = self.context.get(steps[-1].name) if steps else {}

        return self.context

    def _build_steps(self) -> Iterable[GeneratedCodeStep]:
        if self.worker_config.analysis_type == "ae_processing":
            yield from self._build_ae_steps()
        else:
            yield from self._build_protocol_steps()

    def _build_protocol_steps(self) -> Iterable[GeneratedCodeStep]:
        regulation = self.worker_config.input_variables.get("regulation", "21_CFR_50_25")
        yield GeneratedCodeStep(
            name="load_protocol_text",
            description="Load protocol text from file path or provided metadata.",
            code=(
                "from pathlib import Path\n"
                "input_payload = context['input_data']\n"
                "text = input_payload.get('protocol_text', '')\n"
                "pdf_path = input_payload.get('protocol_pdf') or ''\n"
                "if not text and pdf_path:\n"
                "    path = Path(pdf_path)\n"
                "    if path.exists():\n"
                "        try:\n"
                "            text = path.read_text(encoding='utf-8', errors='ignore')\n"
                "        except Exception:\n"
                "            text = ''\n"
                "result = {'full_text': text, 'pdf_path': str(pdf_path)}\n"
            ),
        )
        yield GeneratedCodeStep(
            name="extract_informed_consent",
            description="Heuristically extract informed consent section for review.",
            code=(
                "import re\n"
                "text = context.get('load_protocol_text', {}).get('full_text', '')\n"
                "section = ''\n"
                "match = re.search(r'(section\\s*8\\.?[\\s\\S]+?)(section\\s*9|$)', text, re.IGNORECASE)\n"
                "if match:\n"
                "    section = match.group(1).strip()\n"
                "elif 'informed consent' in text.lower():\n"
                "    start = text.lower().index('informed consent')\n"
                "    section = text[start:start + 1200]\n"
                "result = {'section_text': section}\n"
            ),
        )
        yield GeneratedCodeStep(
            name="evaluate_compliance",
            description="Check section text against key FDA 21 CFR 50.25 keywords.",
            code=(
                "section = context.get('extract_informed_consent', {}).get('section_text', '').lower()\n"
                "keywords = {\n"
                "    '50.25(a)(1)': ['research', 'study', 'experimental'],\n"
                "    '50.25(a)(2)': ['purpose', 'objective', 'aim'],\n"
                "    '50.25(a)(3)': ['duration', 'time', 'timeline'],\n"
                "    '50.25(a)(4)': ['procedures', 'what will happen'],\n"
                "    '50.25(a)(5)': ['risk', 'risk(s)', 'side effect'],\n"
                "    '50.25(a)(6)': ['benefit', 'advantage'],\n"
                "    '50.25(a)(7)': ['alternative', 'other treatment'],\n"
                "    '50.25(a)(8)': ['withdraw', 'stop participation', 'quit'],\n"
                "}\n"
                "violations = []\n"
                "for rule, terms in keywords.items():\n"
                "    found = any(term in section for term in terms)\n"
                "    if not found:\n"
                "        violations.append({\n"
                "            'rule': rule,\n"
                "            'description': 'Missing required disclosure for ' + rule\n"
                "        })\n"
                "passes = len(keywords) - len(violations)\n"
                "score = round(passes / max(len(keywords), 1), 2)\n"
                "result = {\n"
                "    'regulation': '%s',\n"
                "    'compliant': len(violations) == 0,\n"
                "    'violations': violations,\n"
                "    'passes': passes,\n"
                "    'total_checks': len(keywords),\n"
                "    'score': score\n"
                "}\n" % regulation
            ),
        )
        yield GeneratedCodeStep(
            name="finalize_protocol_report",
            description="Compile final protocol compliance report.",
            code=(
                "compliance = context.get('evaluate_compliance', {})\n"
                "summary = 'Protocol is compliant.' if compliance.get('compliant') else 'Protocol has compliance gaps.'\n"
                "result = {\n"
                "    'analysis_type': 'protocol_review',\n"
                "    'compliant': compliance.get('compliant'),\n"
                "    'overall_score': compliance.get('score', 0.0),\n"
                "    'violations': compliance.get('violations', []),\n"
                "    'summary': summary\n"
                "}\n"
            ),
        )

    def _build_ae_steps(self) -> Iterable[GeneratedCodeStep]:
        yield GeneratedCodeStep(
            name="parse_event_text",
            description="Normalise adverse event text for downstream extraction.",
            code=(
                "text = context['input_data'].get('ae_report_text', '')\n"
                "result = {'text': text.lower()}\n"
            ),
        )
        yield GeneratedCodeStep(
            name="extract_ae_entities",
            description="Extract simple structured fields from the adverse event narrative.",
            code=(
                "text = context.get('parse_event_text', {}).get('text', '')\n"
                "drug = context['input_data'].get('drug_name') or 'unknown drug'\n"
                "ae_type = 'unknown adverse event'\n"
                "if 'liver' in text:\n"
                "    ae_type = 'Hepatotoxicity'\n"
                "elif 'rash' in text:\n"
                "    ae_type = 'Dermatological reaction'\n"
                "patient = 'de-identified patient'\n"
                "result = {\n"
                "    'patient': patient,\n"
                "    'drug': drug,\n"
                "    'ae_type': ae_type,\n"
                "}\n"
            ),
        )
        yield GeneratedCodeStep(
            name="assess_causality",
            description="Derive a naive WHO-UMC causality estimate.",
            code=(
                "text = context.get('parse_event_text', {}).get('text', '')\n"
                "score = 0.6\n"
                "if 'rechallenge' in text or 're-challenge' in text:\n"
                "    score += 0.2\n"
                "if 'positive dechallenge' in text:\n"
                "    score += 0.1\n"
                "label = 'Probable' if score >= 0.75 else ('Possible' if score >= 0.5 else 'Unlikely')\n"
                "result = {\n"
                "    'causality': label,\n"
                "    'causality_score': round(score, 2),\n"
                "    'reasoning': 'Heuristic scoring based on known signals.'\n"
                "}\n"
            ),
        )
        yield GeneratedCodeStep(
            name="finalize_ae_report",
            description="Summarise adverse event analysis for reporting.",
            code=(
                "entities = context.get('extract_ae_entities', {})\n"
                "causality = context.get('assess_causality', {})\n"
                "serious_event = any(term in context.get('parse_event_text', {}).get('text', '') for term in ['hospitalisation', 'death', 'life-threatening'])\n"
                "reporting_required = serious_event or causality.get('causality') in ['Probable', 'Certain']\n"
                "result = {\n"
                "    'analysis_type': 'ae_processing',\n"
                "    'ae_type': entities.get('ae_type'),\n"
                "    'drug': entities.get('drug'),\n"
                "    'causality': causality.get('causality'),\n"
                "    'causality_score': causality.get('causality_score'),\n"
                "    'reporting_required': reporting_required,\n"
                "    'reporting_deadline': '2025-11-05' if reporting_required else None,\n"
                "    'reasoning': causality.get('reasoning')\n"
                "}\n"
            ),
        )

    def _build_cache_key(self, input_data: Dict[str, Any]) -> str:
        fingerprint = {
            "analysis_type": self.worker_config.analysis_type,
            "instructions": self.worker_config.instructions,
            "keys": sorted(input_data.keys()),
        }
        return json.dumps(fingerprint, sort_keys=True)
