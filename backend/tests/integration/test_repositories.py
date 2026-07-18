from app.domain.entities import Job, JobStatus, JobType, Prompt, Source, SourceType
from app.infrastructure.persistence.repositories import (
    SqlAlchemyJobRepository,
    SqlAlchemyPromptRepository,
    SqlAlchemySettingsRepository,
    SqlAlchemySourceRepository,
)


def test_source_repository_roundtrip(db_session):
    repo = SqlAlchemySourceRepository(db_session)
    source = Source(title="My Video", type=SourceType.YOUTUBE, url="https://youtu.be/abc", external_id="abc")

    repo.add(source)
    db_session.flush()

    fetched = repo.get(source.id)
    assert fetched is not None
    assert fetched.title == "My Video"
    assert fetched.type == SourceType.YOUTUBE

    repo.delete(source.id)
    db_session.flush()
    assert repo.get(source.id) is None


def test_job_repository_status_transitions(db_session):
    sources = SqlAlchemySourceRepository(db_session)
    jobs = SqlAlchemyJobRepository(db_session)
    source = sources.add(Source(title="Video", type=SourceType.YOUTUBE))
    db_session.flush()

    job = jobs.add(Job(type=JobType.YOUTUBE_SUMMARY, source_id=source.id))
    db_session.flush()
    assert job.status == JobStatus.QUEUED

    job.status = JobStatus.RUNNING
    job.progress = 50
    jobs.update(job)
    db_session.flush()

    refetched = jobs.get(job.id)
    assert refetched.status == JobStatus.RUNNING
    assert refetched.progress == 50


def test_prompt_repository_upsert(db_session):
    repo = SqlAlchemyPromptRepository(db_session)
    repo.upsert(Prompt(key="chunk_system", label="Chunk", content="v1"))
    db_session.flush()
    assert repo.get("chunk_system").content == "v1"

    repo.upsert(Prompt(key="chunk_system", label="Chunk", content="v2"))
    db_session.flush()
    assert repo.get("chunk_system").content == "v2"


def test_settings_repository_get_creates_default_row(db_session):
    repo = SqlAlchemySettingsRepository(db_session)
    settings = repo.get()
    assert settings.llm_model_name == "qwen3.5-9b"

    settings.llm_model_name = "custom-model"
    repo.update(settings)
    db_session.flush()

    assert repo.get().llm_model_name == "custom-model"


def test_settings_repository_persists_youtube_proxy_fields(db_session):
    repo = SqlAlchemySettingsRepository(db_session)
    settings = repo.get()
    assert settings.youtube_proxy_type == "none"

    settings.youtube_proxy_type = "webshare"
    settings.webshare_proxy_username = "wsuser"
    settings.webshare_proxy_password = "wspass"
    repo.update(settings)
    db_session.flush()

    refetched = repo.get()
    assert refetched.youtube_proxy_type == "webshare"
    assert refetched.webshare_proxy_username == "wsuser"
    assert refetched.webshare_proxy_password == "wspass"
