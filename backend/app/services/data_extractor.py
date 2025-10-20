from __future__ import annotations

import json
from typing import Dict


class DataExtractor:
    """LLM-backed data extraction service (simulated)."""

    def extract(self, text: str, schema: Dict) -> Dict:
        # Simulate extraction by returning schema keys with placeholder values
        extracted = {}
        for key, value_type in schema.items():
            if "array" in value_type:
                extracted[key] = []
            elif value_type in {"object", "dict"}:
                extracted[key] = {}
            else:
                extracted[key] = None
        extracted["confidence"] = 0.7
        return extracted
