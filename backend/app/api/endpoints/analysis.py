from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List
import shutil
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile

try:  # pragma: no cover
    from sqlalchemy.orm import Session
except ModuleNotFoundError:  # pragma: no cover
    from ...utils.sqlalchemy_stub import Session

from ...core.chain_of_work import ChainOfWork
from ...core.orchestrator import AnalysisOrchestrator
from ...db.session import SessionLocal, get_db
from ...models.analysis import Analysis, ChainStep
from ...schemas.analysis import AnalysisResponse

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.post("/", response_model=AnalysisResponse)
async def create_analysis(
    files: List[UploadFile] = File(...),
    analysis_type: str = "protocol_review",
    metadata: dict | None = None,
    background_tasks: BackgroundTasks | None = None,
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file must be provided")

    analysis_id = str(uuid.uuid4())
    upload_dir = Path(f"./uploads/{analysis_id}")
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_paths = []
    for file in files:
        destination = upload_dir / file.filename
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        file_paths.append(str(destination))

    analysis = Analysis(
        id=analysis_id,
        type=analysis_type,
        status="pending",
        input_files=file_paths,
        input_metadata=metadata or {},
    )
    try:
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
    except Exception:  # pragma: no cover
        pass

    background_tasks = background_tasks or BackgroundTasks()
    background_tasks.add_task(run_analysis_task, analysis_id)

    return analysis


async def run_analysis_task(analysis_id: str) -> None:
    db = SessionLocal()
    try:
        orchestrator = AnalysisOrchestrator(db)
        await orchestrator.run_analysis(analysis_id)
    finally:
        db.close()


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(analysis_id: str, db: Session = Depends(get_db)):
    analysis = None
    try:
        analysis = db.query(Analysis).filter_by(id=analysis_id).first()
    except Exception:  # pragma: no cover
        pass
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return analysis


@router.get("/{analysis_id}/chain")
async def get_chain_of_work(analysis_id: str, db: Session = Depends(get_db)):
    steps = []
    try:
        steps = (
            db.query(ChainStep)
            .filter_by(analysis_id=analysis_id)
            .order_by(ChainStep.step_number)
            .all()
        )
    except Exception:  # pragma: no cover
        pass
    return {
        "analysis_id": analysis_id,
        "steps": [
            {
                "step": step.step_number,
                "timestamp": step.created_at,
                "action": step.action,
                "reasoning": step.reasoning,
                "confidence": step.confidence,
                "execution_time_ms": step.execution_time_ms,
            }
            for step in steps
        ],
    }


@router.get("/{analysis_id}/export-audit")
async def export_audit_trail(analysis_id: str, db: Session = Depends(get_db)):
    chain = ChainOfWork(analysis_id, db)
    try:
        chain.steps = (
            db.query(ChainStep)
            .filter_by(analysis_id=analysis_id)
            .order_by(ChainStep.step_number)
            .all()
        )
    except Exception:  # pragma: no cover
        chain.steps = []
    return {
        "analysis_id": analysis_id,
        "export_timestamp": datetime.utcnow().isoformat(),
        "audit_trail": chain.export_audit_trail(),
    }
