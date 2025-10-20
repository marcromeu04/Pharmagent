from __future__ import annotations

import logging

from fastapi import FastAPI

from .api.endpoints.analysis import router as analysis_router
from .core.config import get_settings

settings = get_settings()
logging.basicConfig(level=settings.log_level)

app = FastAPI(title="Buildr Pharma System")
app.include_router(analysis_router)


@app.get("/health")
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
