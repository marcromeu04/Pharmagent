from __future__ import annotations

from typing import Dict, List


class ComplianceChecker:
    """Service verifying compliance using simple heuristics and LLM placeholders."""

    def __init__(self) -> None:
        self.regulations = self._load_regulations()

    def check_compliance(self, text: str, regulation: str) -> Dict:
        reg_rules = self.regulations.get(regulation, [])
        violations: List[Dict] = []

        lower_text = text.lower()
        for rule in reg_rules:
            rule_type = rule.get("type")
            if rule_type == "keyword_check":
                keywords = rule.get("keywords", [])
                has_keywords = all(keyword in lower_text for keyword in keywords)
                violations.append(
                    {
                        "rule": rule["id"],
                        "description": rule["description"],
                        "status": "pass" if has_keywords else "fail",
                        "evidence": self._find_evidence(text, keywords),
                        "method": "keyword_check",
                    }
                )
            elif rule_type == "llm_reasoning":
                violations.append(self._check_with_llm(text, rule))

        compliant = all(item.get("status") == "pass" for item in violations)
        passed = sum(1 for item in violations if item.get("status") == "pass")
        total = len(violations)

        return {
            "compliant": compliant,
            "violations": violations,
            "confidence": 0.85 if compliant else 0.75,
            "summary": f"{'Compliant' if compliant else 'Non-compliant'} - {passed}/{total} requirements met",
        }

    def _load_regulations(self) -> Dict:
        return {
            "21_CFR_50_25": [
                {
                    "id": "21 CFR 50.25(a)(1)",
                    "description": "Statement that study involves research",
                    "type": "keyword_check",
                    "keywords": ["research", "study", "experimental"],
                },
                {
                    "id": "21 CFR 50.25(a)(2)",
                    "description": "Purpose of research explained",
                    "type": "llm_reasoning",
                    "prompt": "Does this text clearly explain the purpose of the research?",
                },
            ]
        }

    def _find_evidence(self, text: str, keywords: List[str]) -> str:
        snippets = []
        lower_text = text.lower()
        for keyword in keywords:
            if keyword in lower_text:
                index = lower_text.index(keyword)
                snippet = text[max(0, index - 50) : index + 50]
                snippets.append(snippet.strip())
        return " | ".join(snippets)

    def _check_with_llm(self, text: str, rule: Dict) -> Dict:
        # Placeholder for actual LLM call
        sufficient = len(text.strip()) > 100
        return {
            "rule": rule["id"],
            "description": rule["description"],
            "status": "pass" if sufficient else "fail",
            "evidence": text[:200],
            "method": "llm_reasoning",
        }
