from __future__ import annotations

import importlib

from redis import Redis
from rq import Queue

from app.infrastructure.config import config


class RQJobQueue:
    def __init__(self, redis_url: str | None = None) -> None:
        self.redis = Redis.from_url(redis_url or config.redis_url)
        self.queue = Queue("summarization", connection=self.redis)

    def enqueue(self, func_path: str, *args, job_id: str | None = None) -> str:
        module_name, func_name = func_path.rsplit(":", 1)
        module = importlib.import_module(module_name)
        func = getattr(module, func_name)
        job = self.queue.enqueue(func, *args, job_id=job_id, job_timeout="30m")
        return job.id


class SyncJobQueue:
    """Runs the job inline, synchronously. Used in tests and in `docker compose`
    setups where a separate worker isn't wanted."""

    def enqueue(self, func_path: str, *args, job_id: str | None = None) -> str:
        module_name, func_name = func_path.rsplit(":", 1)
        module = importlib.import_module(module_name)
        func = getattr(module, func_name)
        func(*args)
        return job_id or "sync"
