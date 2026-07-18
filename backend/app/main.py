from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.presentation.api.routers import auth, jobs, prompts, settings, summaries


def create_app() -> FastAPI:
    app = FastAPI(title="Video Summarizer API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(settings.router)
    app.include_router(prompts.router)
    app.include_router(summaries.router)
    app.include_router(jobs.router)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
