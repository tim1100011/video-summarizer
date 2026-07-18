from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.application.use_cases import Dependencies
from app.infrastructure.auth import verify_session_token
from app.infrastructure.config import config
from app.infrastructure.dependency_factory import build_dependencies
from app.infrastructure.jobs.queue import RQJobQueue, SyncJobQueue
from app.infrastructure.persistence.db import SessionLocal

_job_queue = RQJobQueue() if config.job_queue_mode == "rq" else SyncJobQueue()


def get_db() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_dependencies(db: Session = Depends(get_db)) -> Dependencies:
    return build_dependencies(db)


def get_job_queue() -> RQJobQueue | SyncJobQueue:
    return _job_queue


def require_auth(request: Request) -> None:
    token = request.cookies.get(config.session_cookie_name)
    if not token or not verify_session_token(token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
