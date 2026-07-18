import uuid

from app.application.use_cases import (
    Dependencies,
    create_youtube_job,
    delete_summary,
    export_summaries_zip,
    export_summary_to_obsidian,
    get_summary_detail,
    run_youtube_summary_job,
)
from app.domain.entities import JobStatus
from tests.fakes import FailingLLMClient


def test_run_youtube_summary_job_success(deps: Dependencies):
    job = create_youtube_job(deps, "https://youtu.be/abc", "abc", "My Video", channel="Some Channel")

    run_youtube_summary_job(deps, job.id)

    updated_job = deps.jobs.get(job.id)
    assert updated_job.status == JobStatus.SUCCEEDED
    assert updated_job.progress == 100

    summary = deps.summaries.get_by_source(job.source_id)
    assert summary is not None
    assert "fake summary" in deps.file_store.read(summary.file_path)


def test_run_youtube_summary_job_marks_failed_on_llm_error(deps: Dependencies):
    deps.llm = FailingLLMClient()
    job = create_youtube_job(deps, "https://youtu.be/abc", "abc", "My Video", channel=None)

    run_youtube_summary_job(deps, job.id)

    updated_job = deps.jobs.get(job.id)
    assert updated_job.status == JobStatus.FAILED
    assert updated_job.error_message


def test_empty_transcript_marks_job_failed(deps: Dependencies):
    deps.youtube_fetcher.text = ""
    job = create_youtube_job(deps, "https://youtu.be/abc", "abc", "My Video", channel=None)

    run_youtube_summary_job(deps, job.id)

    assert deps.jobs.get(job.id).status == JobStatus.FAILED


def test_obsidian_auto_export_triggered_when_enabled(deps: Dependencies):
    settings = deps.settings.get()
    settings.obsidian_auto_export = True
    deps.settings.update(settings)

    job = create_youtube_job(deps, "https://youtu.be/abc", "abc", "My Video", channel=None)
    run_youtube_summary_job(deps, job.id)

    assert len(deps.obsidian_exporter.exported) == 1


def test_manual_obsidian_export(deps: Dependencies):
    job = create_youtube_job(deps, "https://youtu.be/abc", "abc", "My Video", channel=None)
    run_youtube_summary_job(deps, job.id)
    summary = deps.summaries.get_by_source(job.source_id)

    export_summary_to_obsidian(deps, summary.id)

    assert len(deps.obsidian_exporter.exported) == 1


def test_export_unknown_summary_raises(deps: Dependencies):
    try:
        export_summary_to_obsidian(deps, uuid.uuid4())
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_export_zip_contains_summary_and_transcript(deps: Dependencies):
    job = create_youtube_job(deps, "https://youtu.be/abc", "abc", "My Video", channel=None)
    run_youtube_summary_job(deps, job.id)

    zip_bytes = export_summaries_zip(deps)

    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        assert any(name.startswith("summaries/") for name in names)
        assert any(name.startswith("transcripts/") for name in names)


def test_delete_summary(deps: Dependencies):
    job = create_youtube_job(deps, "https://youtu.be/abc", "abc", "My Video", channel=None)
    run_youtube_summary_job(deps, job.id)
    summary = deps.summaries.get_by_source(job.source_id)

    delete_summary(deps, summary.id)

    assert deps.summaries.get(summary.id) is None


def test_get_summary_detail_returns_none_when_missing(deps: Dependencies):
    assert get_summary_detail(deps, uuid.uuid4()) is None
