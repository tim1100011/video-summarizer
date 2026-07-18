from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SourceModel(Base):
    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(500))
    type: Mapped[str] = mapped_column(String(20))
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    channel: Mapped[str | None] = mapped_column(String(300), nullable=True)
    original_filename: Mapped[str | None] = mapped_column(String(500), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class TranscriptModel(Base):
    __tablename__ = "transcripts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("sources.id"))
    file_path: Mapped[str] = mapped_column(String(1000))
    language: Mapped[str] = mapped_column(String(20))
    char_count: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class SummaryModel(Base):
    __tablename__ = "summaries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("sources.id"))
    transcript_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("transcripts.id"))
    file_path: Mapped[str] = mapped_column(String(1000))
    model_name: Mapped[str] = mapped_column(String(200))
    chunk_prompt_key: Mapped[str] = mapped_column(String(100), default="chunk_system")
    final_prompt_key: Mapped[str] = mapped_column(String(100), default="final_system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class JobModel(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type: Mapped[str] = mapped_column(String(30))
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("sources.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    rq_job_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class PromptModel(Base):
    __tablename__ = "prompts"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    label: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class AppSettingsModel(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    llm_base_url: Mapped[str] = mapped_column(String(500), default="http://localhost:1234/v1")
    llm_api_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    llm_model_name: Mapped[str] = mapped_column(String(200), default="qwen3.5-9b")
    llm_temperature: Mapped[float] = mapped_column(Float, default=0.3)
    llm_max_tokens: Mapped[int] = mapped_column(Integer, default=8192)
    disable_thinking: Mapped[bool] = mapped_column(Boolean, default=True)
    preferred_languages: Mapped[str] = mapped_column(String(200), default="en,en-US,en-GB")
    chunk_size: Mapped[int] = mapped_column(Integer, default=24_000)
    chunk_overlap: Mapped[int] = mapped_column(Integer, default=500)
    obsidian_vault_subpath: Mapped[str] = mapped_column(String(300), default="Sources/YouTube")
    obsidian_auto_export: Mapped[bool] = mapped_column(Boolean, default=False)
    auth_password_hash: Mapped[str | None] = mapped_column(String(300), nullable=True)
    youtube_proxy_type: Mapped[str] = mapped_column(String(20), default="none")
    youtube_proxy_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    webshare_proxy_username: Mapped[str | None] = mapped_column(String(300), nullable=True)
    webshare_proxy_password: Mapped[str | None] = mapped_column(String(300), nullable=True)
