"""Application use cases. Each orchestrates domain ports; no framework imports."""
from __future__ import annotations

import io
import os
import uuid
import zipfile
from dataclasses import dataclass

from app.application.summarization_pipeline import summarize_transcript
from app.domain.entities import (
    AppSettings,
    Job,
    JobStatus,
    JobType,
    Prompt,
    Source,
    SourceType,
    Summary,
    Transcript,
)
from app.domain.ports import (
    AudioTranscriber,
    FileStore,
    JobRepository,
    LLMClient,
    ObsidianExporter,
    PromptRepository,
    SettingsRepository,
    SourceRepository,
    SummaryRepository,
    TranscriptFetcher,
    TranscriptRepository,
)


@dataclass
class Dependencies:
    sources: SourceRepository
    transcripts: TranscriptRepository
    summaries: SummaryRepository
    jobs: JobRepository
    prompts: PromptRepository
    settings: SettingsRepository
    llm: LLMClient
    youtube_fetcher: TranscriptFetcher
    audio_transcriber: AudioTranscriber
    file_store: FileStore
    obsidian_exporter: ObsidianExporter


def create_youtube_job(deps: Dependencies, url: str, video_id: str, title: str, channel: str | None) -> Job:
    source = deps.sources.add(
        Source(title=title, type=SourceType.YOUTUBE, url=url, external_id=video_id, channel=channel)
    )
    return deps.jobs.add(Job(type=JobType.YOUTUBE_SUMMARY, source_id=source.id))


def create_upload_job(deps: Dependencies, title: str, original_filename: str) -> Job:
    source = deps.sources.add(Source(title=title, type=SourceType.UPLOAD, original_filename=original_filename))
    return deps.jobs.add(Job(type=JobType.UPLOAD_SUMMARY, source_id=source.id))


def create_recording_job(deps: Dependencies, title: str, original_filename: str) -> Job:
    source = deps.sources.add(Source(title=title, type=SourceType.RECORDING, original_filename=original_filename))
    return deps.jobs.add(Job(type=JobType.RECORDING_SUMMARY, source_id=source.id))


def _run_pipeline(deps: Dependencies, job: Job, source: Source, transcript_text: str) -> None:
    settings = deps.settings.get()

    transcript_path = deps.file_store.save_transcript(source, transcript_text)
    transcript = deps.transcripts.add(
        Transcript(source_id=source.id, file_path=transcript_path, language="auto", char_count=len(transcript_text))
    )

    job.status = JobStatus.RUNNING
    job.progress = 50
    job.message = "Summarizing with local model..."
    deps.jobs.update(job)

    summary_body = summarize_transcript(deps.llm, deps.prompts, settings, transcript_text, source.title)
    document = (
        f"# {source.title}\n\n"
        f"> **Source:** {source.url or source.original_filename}\n"
        f"> **Model:** {settings.llm_model_name}\n\n---\n\n{summary_body}\n"
    )
    summary_path = deps.file_store.save_summary(source, document)
    summary = deps.summaries.add(
        Summary(source_id=source.id, transcript_id=transcript.id, file_path=summary_path, model_name=settings.llm_model_name)
    )

    if settings.obsidian_auto_export:
        deps.obsidian_exporter.export(source, summary, transcript, settings)

    job.status = JobStatus.SUCCEEDED
    job.progress = 100
    job.message = "Done"
    deps.jobs.update(job)


def run_youtube_summary_job(deps: Dependencies, job_id: uuid.UUID) -> None:
    job = deps.jobs.get(job_id)
    if job is None or job.source_id is None:
        return
    source = deps.sources.get(job.source_id)
    if source is None:
        return
    try:
        job.status = JobStatus.RUNNING
        job.progress = 10
        job.message = "Fetching transcript..."
        deps.jobs.update(job)

        if not source.external_id:
            raise RuntimeError("YouTube source is missing a video id")

        settings = deps.settings.get()
        transcript_text = deps.youtube_fetcher.fetch(source.external_id, settings.preferred_languages, settings)
        if not transcript_text:
            raise RuntimeError("Transcript was empty")

        _run_pipeline(deps, job, source, transcript_text)
    except Exception as exc:  # noqa: BLE001 - job failure must be persisted, not raised
        job.status = JobStatus.FAILED
        job.error_message = str(exc)
        deps.jobs.update(job)


def run_upload_summary_job(deps: Dependencies, job_id: uuid.UUID, audio_path: str) -> None:
    job = deps.jobs.get(job_id)
    if job is None or job.source_id is None:
        return
    source = deps.sources.get(job.source_id)
    if source is None:
        return
    try:
        job.status = JobStatus.RUNNING
        job.progress = 10
        job.message = "Transcribing audio locally..."
        deps.jobs.update(job)

        transcript_text = deps.audio_transcriber.transcribe(audio_path)
        if not transcript_text:
            raise RuntimeError("Transcription produced no text")

        _run_pipeline(deps, job, source, transcript_text)
    except Exception as exc:  # noqa: BLE001
        job.status = JobStatus.FAILED
        job.error_message = str(exc)
        deps.jobs.update(job)


# Recording jobs go through the same pipeline as uploads once audio is extracted.
run_recording_summary_job = run_upload_summary_job


def update_settings(deps: Dependencies, settings: AppSettings) -> AppSettings:
    return deps.settings.update(settings)


def get_settings(deps: Dependencies) -> AppSettings:
    return deps.settings.get()


def list_prompts(deps: Dependencies) -> list[Prompt]:
    return deps.prompts.list()


def update_prompt(deps: Dependencies, key: str, content: str, label: str) -> Prompt:
    return deps.prompts.upsert(Prompt(key=key, label=label, content=content, is_default=False))


def list_summaries(deps: Dependencies, limit: int = 50, offset: int = 0, search: str | None = None) -> list[Summary]:
    return deps.summaries.list(limit=limit, offset=offset, search=search)


def get_summary_detail(deps: Dependencies, summary_id: uuid.UUID) -> tuple[Summary, Source, Transcript] | None:
    summary = deps.summaries.get(summary_id)
    if not summary:
        return None
    source = deps.sources.get(summary.source_id)
    transcript = deps.transcripts.get_by_source(summary.source_id)
    if not source or not transcript:
        return None
    return summary, source, transcript


def delete_summary(deps: Dependencies, summary_id: uuid.UUID) -> None:
    deps.summaries.delete(summary_id)


def export_summary_to_obsidian(deps: Dependencies, summary_id: uuid.UUID) -> None:
    detail = get_summary_detail(deps, summary_id)
    if not detail:
        raise ValueError("Summary not found")
    summary, source, transcript = detail
    settings = deps.settings.get()
    deps.obsidian_exporter.export(source, summary, transcript, settings)


def export_summaries_zip(deps: Dependencies, summary_ids: list[uuid.UUID] | None = None) -> bytes:
    summaries = (
        [deps.summaries.get(sid) for sid in summary_ids] if summary_ids else deps.summaries.list(limit=10_000)
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for summary in summaries:
            if not summary:
                continue
            transcript = deps.transcripts.get_by_source(summary.source_id)
            zf.writestr(f"summaries/{os.path.basename(summary.file_path)}", deps.file_store.read(summary.file_path))
            if transcript:
                zf.writestr(
                    f"transcripts/{os.path.basename(transcript.file_path)}", deps.file_store.read(transcript.file_path)
                )
    return buffer.getvalue()
