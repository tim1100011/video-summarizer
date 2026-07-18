from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.application.use_cases import Dependencies
from app.main import create_app
from app.presentation.api.deps import get_dependencies, get_db, get_job_queue, require_auth
from app.infrastructure.persistence.models import AppSettingsModel
from tests.fakes import (
    FakeAudioTranscriber,
    FakeFileStore,
    FakeJobQueue,
    FakeJobRepository,
    FakeLLMClient,
    FakeObsidianExporter,
    FakePromptRepository,
    FakeSettingsRepository,
    FakeSourceRepository,
    FakeSummaryRepository,
    FakeTranscriptRepository,
    FakeYoutubeTranscriptFetcher,
)


@pytest.fixture
def api_deps() -> Dependencies:
    return Dependencies(
        sources=FakeSourceRepository(),
        transcripts=FakeTranscriptRepository(),
        summaries=FakeSummaryRepository(),
        jobs=FakeJobRepository(),
        prompts=FakePromptRepository(),
        settings=FakeSettingsRepository(),
        llm=FakeLLMClient(),
        youtube_fetcher=FakeYoutubeTranscriptFetcher(),
        audio_transcriber=FakeAudioTranscriber(),
        file_store=FakeFileStore(),
        obsidian_exporter=FakeObsidianExporter(),
    )


@pytest.fixture
def job_queue() -> FakeJobQueue:
    return FakeJobQueue()


@pytest.fixture
def client(api_deps: Dependencies, job_queue: FakeJobQueue) -> TestClient:
    """A client with auth bypassed and all infra replaced by in-memory fakes."""
    app = create_app()
    app.dependency_overrides[get_dependencies] = lambda: api_deps
    app.dependency_overrides[get_job_queue] = lambda: job_queue
    app.dependency_overrides[require_auth] = lambda: None
    return TestClient(app)


@pytest.fixture
def sqlite_session_factory():
    """A minimal SQLite-backed session, used only for the real auth/login flow
    (AppSettingsModel has no Postgres-specific column types)."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    AppSettingsModel.__table__.create(engine)
    factory = sessionmaker(bind=engine)
    return factory


@pytest.fixture
def auth_client(sqlite_session_factory) -> TestClient:
    app = create_app()

    def _get_db():
        session = sqlite_session_factory()
        try:
            yield session
            session.commit()
        finally:
            session.close()

    app.dependency_overrides[get_db] = _get_db
    return TestClient(app)
