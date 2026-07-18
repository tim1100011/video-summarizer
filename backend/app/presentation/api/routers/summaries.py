from __future__ import annotations

import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response

from app.application.use_cases import (
    Dependencies,
    create_recording_job,
    create_upload_job,
    create_youtube_job,
    delete_summary,
    export_summaries_zip,
    export_summary_to_obsidian,
    get_summary_detail,
    list_summaries,
)
from app.infrastructure.filestore import LocalFileStore
from app.infrastructure.jobs.queue import RQJobQueue, SyncJobQueue
from app.infrastructure.transcription.audio_extraction import extract_audio
from app.infrastructure.youtube.client import extract_video_id, get_video_title
from app.presentation.api.deps import get_dependencies, get_job_queue, require_auth
from app.presentation.api.schemas import JobSchema, SourceSchema, SummaryDetailSchema, SummarySchema, YoutubeSubmitRequest

router = APIRouter(prefix="/api/summaries", tags=["summaries"], dependencies=[Depends(require_auth)])


@router.post("/youtube", response_model=JobSchema)
def submit_youtube(
    payload: YoutubeSubmitRequest,
    deps: Dependencies = Depends(get_dependencies),
    queue: RQJobQueue | SyncJobQueue = Depends(get_job_queue),
) -> JobSchema:
    video_id = extract_video_id(payload.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Could not recognize a YouTube video id in that URL")
    title = get_video_title(video_id)
    job = create_youtube_job(deps, payload.url, video_id, title, channel=None)
    queue.enqueue("app.worker.jobs:run_youtube_job", str(job.id), job_id=str(job.id))
    return JobSchema(id=job.id, type=job.type.value, status=job.status.value, progress=job.progress)


@router.post("/upload", response_model=JobSchema)
async def submit_upload(
    file: UploadFile,
    deps: Dependencies = Depends(get_dependencies),
    queue: RQJobQueue | SyncJobQueue = Depends(get_job_queue),
) -> JobSchema:
    return await _submit_file(file, deps, queue, create_upload_job, "app.worker.jobs:run_upload_job")


@router.post("/recording", response_model=JobSchema)
async def submit_recording(
    file: UploadFile,
    deps: Dependencies = Depends(get_dependencies),
    queue: RQJobQueue | SyncJobQueue = Depends(get_job_queue),
) -> JobSchema:
    return await _submit_file(file, deps, queue, create_recording_job, "app.worker.jobs:run_recording_job")


async def _submit_file(file: UploadFile, deps: Dependencies, queue, job_factory, func_path: str) -> JobSchema:
    file_store = LocalFileStore()
    original_name = file.filename or "upload"

    # The client-provided filename is never trusted for path construction —
    # it can contain "/" (e.g. a browser's default recording name embeds a
    # locale-formatted date/time like "7/18/2026, 6:58:37 PM") or ".." path
    # traversal segments. Only a sanitized extension is kept; the on-disk
    # name is a fresh UUID.
    raw_ext = os.path.splitext(original_name)[1]
    safe_ext = "." + "".join(ch for ch in raw_ext[1:] if ch.isalnum())[:10] if raw_ext.startswith(".") else ""
    if safe_ext == ".":
        safe_ext = ""
    raw_filename = f"{uuid.uuid4()}{safe_ext}"
    raw_path = file_store.upload_path(raw_filename)
    with open(raw_path, "wb") as f:
        f.write(await file.read())

    audio_path = raw_path + ".wav"
    extract_audio(raw_path, audio_path)

    title = os.path.splitext(os.path.basename(original_name))[0]
    job = job_factory(deps, title, original_name)
    queue.enqueue(func_path, str(job.id), audio_path, job_id=str(job.id))
    return JobSchema(id=job.id, type=job.type.value, status=job.status.value, progress=job.progress)


@router.get("", response_model=list[SummarySchema])
def read_summaries(
    limit: int = 50, offset: int = 0, search: str | None = None, deps: Dependencies = Depends(get_dependencies)
) -> list[SummarySchema]:
    summaries = list_summaries(deps, limit=limit, offset=offset, search=search)
    result = []
    for s in summaries:
        source = deps.sources.get(s.source_id)
        if not source:
            continue
        result.append(SummarySchema(id=s.id, source=SourceSchema(**vars(source)), model_name=s.model_name, created_at=s.created_at))
    return result


@router.get("/{summary_id}", response_model=SummaryDetailSchema)
def read_summary(summary_id: uuid.UUID, deps: Dependencies = Depends(get_dependencies)) -> SummaryDetailSchema:
    detail = get_summary_detail(deps, summary_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Summary not found")
    summary, source, transcript = detail
    return SummaryDetailSchema(
        id=summary.id,
        source=SourceSchema(**vars(source)),
        model_name=summary.model_name,
        created_at=summary.created_at,
        summary_markdown=deps.file_store.read(summary.file_path),
        transcript_text=deps.file_store.read(transcript.file_path),
    )


@router.delete("/{summary_id}", status_code=204)
def remove_summary(summary_id: uuid.UUID, deps: Dependencies = Depends(get_dependencies)) -> None:
    delete_summary(deps, summary_id)


@router.post("/{summary_id}/export/obsidian", status_code=204)
def export_to_obsidian(summary_id: uuid.UUID, deps: Dependencies = Depends(get_dependencies)) -> None:
    try:
        export_summary_to_obsidian(deps, summary_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/export/zip")
def download_zip(ids: str | None = None, deps: Dependencies = Depends(get_dependencies)) -> Response:
    summary_ids = [uuid.UUID(i) for i in ids.split(",")] if ids else None
    content = export_summaries_zip(deps, summary_ids)
    return Response(
        content=content,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=summaries.zip"},
    )
