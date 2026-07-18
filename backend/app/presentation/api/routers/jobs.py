from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.application.use_cases import Dependencies
from app.presentation.api.deps import get_dependencies, require_auth
from app.presentation.api.schemas import JobSchema

router = APIRouter(prefix="/api/jobs", tags=["jobs"], dependencies=[Depends(require_auth)])


@router.get("/{job_id}", response_model=JobSchema)
def read_job(job_id: uuid.UUID, deps: Dependencies = Depends(get_dependencies)) -> JobSchema:
    job = deps.jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobSchema(
        id=job.id, type=job.type.value, status=job.status.value, progress=job.progress,
        message=job.message, error_message=job.error_message,
    )
