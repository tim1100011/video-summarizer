"""RQ-callable job functions. Each opens its own DB session (worker process is
separate from the API process) and delegates to the application use cases."""
from __future__ import annotations

import uuid

from app.application.use_cases import run_recording_summary_job, run_upload_summary_job, run_youtube_summary_job
from app.infrastructure.dependency_factory import build_dependencies
from app.infrastructure.persistence.db import SessionLocal


def run_youtube_job(job_id: str) -> None:
    session = SessionLocal()
    try:
        deps = build_dependencies(session)
        run_youtube_summary_job(deps, uuid.UUID(job_id))
        session.commit()
    finally:
        session.close()


def run_upload_job(job_id: str, audio_path: str) -> None:
    session = SessionLocal()
    try:
        deps = build_dependencies(session)
        run_upload_summary_job(deps, uuid.UUID(job_id), audio_path)
        session.commit()
    finally:
        session.close()


def run_recording_job(job_id: str, audio_path: str) -> None:
    session = SessionLocal()
    try:
        deps = build_dependencies(session)
        run_recording_summary_job(deps, uuid.UUID(job_id), audio_path)
        session.commit()
    finally:
        session.close()
