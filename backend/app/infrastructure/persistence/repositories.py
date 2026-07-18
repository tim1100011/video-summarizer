from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.entities import AppSettings, Job, JobStatus, JobType, Prompt, Source, SourceType, Summary, Transcript
from app.infrastructure.persistence.models import (
    AppSettingsModel,
    JobModel,
    PromptModel,
    SourceModel,
    SummaryModel,
    TranscriptModel,
)


def _source_to_entity(m: SourceModel) -> Source:
    return Source(
        id=m.id,
        title=m.title,
        type=SourceType(m.type),
        url=m.url,
        external_id=m.external_id,
        channel=m.channel,
        original_filename=m.original_filename,
        duration_seconds=m.duration_seconds,
        created_at=m.created_at,
    )


class SqlAlchemySourceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, source: Source) -> Source:
        model = SourceModel(
            id=source.id,
            title=source.title,
            type=source.type.value,
            url=source.url,
            external_id=source.external_id,
            channel=source.channel,
            original_filename=source.original_filename,
            duration_seconds=source.duration_seconds,
        )
        self.session.add(model)
        self.session.flush()
        return _source_to_entity(model)

    def get(self, source_id: uuid.UUID) -> Source | None:
        model = self.session.get(SourceModel, source_id)
        return _source_to_entity(model) if model else None

    def list(self, limit: int = 50, offset: int = 0, search: str | None = None) -> list[Source]:
        stmt = select(SourceModel).order_by(SourceModel.created_at.desc()).limit(limit).offset(offset)
        if search:
            stmt = stmt.where(SourceModel.title.ilike(f"%{search}%"))
        return [_source_to_entity(m) for m in self.session.scalars(stmt)]

    def delete(self, source_id: uuid.UUID) -> None:
        model = self.session.get(SourceModel, source_id)
        if model:
            self.session.delete(model)


class SqlAlchemyTranscriptRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, transcript: Transcript) -> Transcript:
        model = TranscriptModel(
            id=transcript.id,
            source_id=transcript.source_id,
            file_path=transcript.file_path,
            language=transcript.language,
            char_count=transcript.char_count,
        )
        self.session.add(model)
        self.session.flush()
        return transcript

    def get_by_source(self, source_id: uuid.UUID) -> Transcript | None:
        stmt = select(TranscriptModel).where(TranscriptModel.source_id == source_id)
        model = self.session.scalars(stmt).first()
        if not model:
            return None
        return Transcript(
            id=model.id,
            source_id=model.source_id,
            file_path=model.file_path,
            language=model.language,
            char_count=model.char_count,
            created_at=model.created_at,
        )


class SqlAlchemySummaryRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, summary: Summary) -> Summary:
        model = SummaryModel(
            id=summary.id,
            source_id=summary.source_id,
            transcript_id=summary.transcript_id,
            file_path=summary.file_path,
            model_name=summary.model_name,
            chunk_prompt_key=summary.chunk_prompt_key,
            final_prompt_key=summary.final_prompt_key,
        )
        self.session.add(model)
        self.session.flush()
        return summary

    def _to_entity(self, model: SummaryModel) -> Summary:
        return Summary(
            id=model.id,
            source_id=model.source_id,
            transcript_id=model.transcript_id,
            file_path=model.file_path,
            model_name=model.model_name,
            chunk_prompt_key=model.chunk_prompt_key,
            final_prompt_key=model.final_prompt_key,
            created_at=model.created_at,
        )

    def get(self, summary_id: uuid.UUID) -> Summary | None:
        model = self.session.get(SummaryModel, summary_id)
        return self._to_entity(model) if model else None

    def get_by_source(self, source_id: uuid.UUID) -> Summary | None:
        stmt = select(SummaryModel).where(SummaryModel.source_id == source_id)
        model = self.session.scalars(stmt).first()
        return self._to_entity(model) if model else None

    def list(self, limit: int = 50, offset: int = 0, search: str | None = None) -> list[Summary]:
        stmt = select(SummaryModel).order_by(SummaryModel.created_at.desc()).limit(limit).offset(offset)
        return [self._to_entity(m) for m in self.session.scalars(stmt)]

    def delete(self, summary_id: uuid.UUID) -> None:
        model = self.session.get(SummaryModel, summary_id)
        if model:
            self.session.delete(model)


class SqlAlchemyJobRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _to_entity(self, model: JobModel) -> Job:
        return Job(
            id=model.id,
            type=JobType(model.type),
            source_id=model.source_id,
            status=JobStatus(model.status),
            progress=model.progress,
            message=model.message,
            error_message=model.error_message,
            rq_job_id=model.rq_job_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def add(self, job: Job) -> Job:
        model = JobModel(
            id=job.id,
            type=job.type.value,
            source_id=job.source_id,
            status=job.status.value,
            progress=job.progress,
            message=job.message,
            error_message=job.error_message,
            rq_job_id=job.rq_job_id,
        )
        self.session.add(model)
        self.session.flush()
        return self._to_entity(model)

    def get(self, job_id: uuid.UUID) -> Job | None:
        model = self.session.get(JobModel, job_id)
        return self._to_entity(model) if model else None

    def update(self, job: Job) -> Job:
        model = self.session.get(JobModel, job.id)
        if not model:
            raise ValueError(f"Job {job.id} not found")
        model.status = job.status.value
        model.progress = job.progress
        model.message = job.message
        model.error_message = job.error_message
        model.rq_job_id = job.rq_job_id
        self.session.flush()
        return self._to_entity(model)


class SqlAlchemyPromptRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, key: str) -> Prompt | None:
        model = self.session.get(PromptModel, key)
        if not model:
            return None
        return Prompt(key=model.key, label=model.label, content=model.content, is_default=model.is_default, updated_at=model.updated_at)

    def list(self) -> list[Prompt]:
        stmt = select(PromptModel)
        return [
            Prompt(key=m.key, label=m.label, content=m.content, is_default=m.is_default, updated_at=m.updated_at)
            for m in self.session.scalars(stmt)
        ]

    def upsert(self, prompt: Prompt) -> Prompt:
        model = self.session.get(PromptModel, prompt.key)
        if model:
            model.label = prompt.label
            model.content = prompt.content
            model.is_default = prompt.is_default
        else:
            model = PromptModel(key=prompt.key, label=prompt.label, content=prompt.content, is_default=prompt.is_default)
            self.session.add(model)
        self.session.flush()
        return prompt


class SqlAlchemySettingsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _get_model(self) -> AppSettingsModel:
        model = self.session.get(AppSettingsModel, 1)
        if not model:
            model = AppSettingsModel(id=1)
            self.session.add(model)
            self.session.flush()
        return model

    def get(self) -> AppSettings:
        m = self._get_model()
        return AppSettings(
            llm_base_url=m.llm_base_url,
            llm_api_key=m.llm_api_key,
            llm_model_name=m.llm_model_name,
            llm_temperature=m.llm_temperature,
            llm_max_tokens=m.llm_max_tokens,
            disable_thinking=m.disable_thinking,
            preferred_languages=m.preferred_languages.split(","),
            chunk_size=m.chunk_size,
            chunk_overlap=m.chunk_overlap,
            obsidian_vault_subpath=m.obsidian_vault_subpath,
            obsidian_auto_export=m.obsidian_auto_export,
            auth_password_hash=m.auth_password_hash,
            youtube_proxy_type=m.youtube_proxy_type,
            youtube_proxy_url=m.youtube_proxy_url,
            webshare_proxy_username=m.webshare_proxy_username,
            webshare_proxy_password=m.webshare_proxy_password,
        )

    def update(self, settings: AppSettings) -> AppSettings:
        m = self._get_model()
        m.llm_base_url = settings.llm_base_url
        m.llm_api_key = settings.llm_api_key
        m.llm_model_name = settings.llm_model_name
        m.llm_temperature = settings.llm_temperature
        m.llm_max_tokens = settings.llm_max_tokens
        m.disable_thinking = settings.disable_thinking
        m.preferred_languages = ",".join(settings.preferred_languages)
        m.chunk_size = settings.chunk_size
        m.chunk_overlap = settings.chunk_overlap
        m.obsidian_vault_subpath = settings.obsidian_vault_subpath
        m.obsidian_auto_export = settings.obsidian_auto_export
        if settings.auth_password_hash is not None:
            m.auth_password_hash = settings.auth_password_hash
        m.youtube_proxy_type = settings.youtube_proxy_type
        m.youtube_proxy_url = settings.youtube_proxy_url
        m.webshare_proxy_username = settings.webshare_proxy_username
        m.webshare_proxy_password = settings.webshare_proxy_password
        self.session.flush()
        return self.get()
