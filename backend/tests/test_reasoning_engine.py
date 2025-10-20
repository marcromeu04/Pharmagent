from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.core.chain_of_work import ChainOfWork  # noqa: E402
from app.core.kpu import KPU  # noqa: E402
from app.core.worker_builder import WorkerBuilder  # noqa: E402


class DummySession:
    def add(self, *_: Any, **__: Any) -> None:  # pragma: no cover - no-op for tests
        pass

    def commit(self) -> None:  # pragma: no cover - no-op for tests
        pass

    def refresh(self, *_: Any, **__: Any) -> None:  # pragma: no cover - no-op for tests
        pass


def test_worker_builder_produces_protocol_configuration() -> None:
    builder = WorkerBuilder()
    config = builder.configure_worker("protocol_review", {"regulation": "21_CFR_50_25"})

    assert "Read clinical trial protocol" in config.instructions
    assert "protocol_pdf" in config.input_variables
    assert config.analysis_type == "protocol_review"


def test_kpu_generates_code_and_results() -> None:
    builder = WorkerBuilder()
    config = builder.configure_worker("protocol_review", {})
    chain = ChainOfWork("analysis-1", DummySession())
    kpu = KPU(config)

    protocol_text = (
        "Section 8. Informed Consent\n"
        "This research study explains the purpose of the trial, the duration, the procedures, "
        "and the foreseeable risks. Participants may withdraw at any time and have information "
        "about alternative treatments and benefits."
    )

    context = kpu.execute({"protocol_text": protocol_text}, chain)
    final_result = context.get("final_result")

    assert final_result is not None
    assert final_result["analysis_type"] == "protocol_review"
    assert "violations" in final_result
    assert any(getattr(step, "code", None) for step in chain.steps)


def test_kpu_cache_reuse(tmp_path: Path) -> None:
    builder = WorkerBuilder()
    config = builder.configure_worker("ae_processing", {})
    shared_cache: dict[str, list] = {}

    session = DummySession()
    chain_first = ChainOfWork("analysis-first", session)
    kpu_first = KPU(config, code_cache=shared_cache)
    kpu_first.execute({"ae_report_text": "Patient experienced rash after rechallenge."}, chain_first)

    chain_second = ChainOfWork("analysis-second", session)
    kpu_second = KPU(config, code_cache=shared_cache)
    kpu_second.execute({"ae_report_text": "Serious liver injury noted."}, chain_second)

    generation_methods = [step.method_used for step in chain_second.steps if step.action.startswith("generate_code_step")]
    assert "code_reuse" in generation_methods
