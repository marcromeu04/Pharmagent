from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import Mock

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.core.reasoning_engine import ReasoningEngine  # noqa: E402
from app.core.execution_engine import ExecutionEngine  # noqa: E402


def test_reasoning_engine_plan_generation():
    engine = ReasoningEngine()
    chain = Mock()

    plan = engine.plan_analysis(
        analysis_type="protocol_review",
        input_data={"documents": ["protocol.pdf"]},
        chain=chain,
    )

    assert isinstance(plan, list)
    assert len(plan) > 0
    assert all("action" in step for step in plan)
    assert all("expected_output" in step for step in plan)


def test_execution_engine():
    engine = ExecutionEngine()
    chain = Mock()

    result = engine.execute_step(
        step={"action": "compare_prices", "values": [100, 150, 120]},
        context={},
        chain=chain,
    )

    assert result["success"] is True
    assert "result" in result


def test_synthesize_protocol_results():
    engine = ReasoningEngine()
    chain = Mock()

    context = {
        "analysis_type": "protocol_review",
        "check_fda_compliance": {
            "compliant": False,
            "violations": [
                {"rule": "21 CFR 50.25(a)(1)", "status": "pass"},
                {"rule": "21 CFR 50.25(a)(2)", "status": "fail"},
            ],
            "summary": "Protocol is 50% compliant. 1 issue found.",
        },
    }

    result = engine.synthesize_results(context, chain)

    assert result["analysis_type"] == "protocol_review"
    assert result["overall_score"] == 0.5
    assert len(result["violations"]) == 2
