"""RQ worker process entrypoint: `python -m app.worker.entrypoint`."""
from __future__ import annotations

from redis import Redis
from rq import Worker

from app.infrastructure.config import config


def main() -> None:
    redis_conn = Redis.from_url(config.redis_url)
    worker = Worker(["summarization"], connection=redis_conn)
    worker.work()


if __name__ == "__main__":
    main()
