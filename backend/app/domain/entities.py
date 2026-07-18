"""Framework-free domain entities. No SQLAlchemy, no FastAPI, no I/O."""
from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass, field
from datetime import datetime


def new_id() -> uuid.UUID:
    return uuid.uuid4()


class SourceType(str, enum.Enum):
    YOUTUBE = "youtube"
    UPLOAD = "upload"
    RECORDING = "recording"


class JobType(str, enum.Enum):
    YOUTUBE_SUMMARY = "youtube_summary"
    UPLOAD_SUMMARY = "upload_summary"
    RECORDING_SUMMARY = "recording_summary"


class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass
class Source:
    title: str
    type: SourceType
    id: uuid.UUID = field(default_factory=new_id)
    url: str | None = None
    external_id: str | None = None  # e.g. YouTube video id
    channel: str | None = None
    original_filename: str | None = None
    duration_seconds: float | None = None
    created_at: datetime | None = None


@dataclass
class Transcript:
    source_id: uuid.UUID
    file_path: str
    language: str
    char_count: int
    id: uuid.UUID = field(default_factory=new_id)
    created_at: datetime | None = None


@dataclass
class Summary:
    source_id: uuid.UUID
    transcript_id: uuid.UUID
    file_path: str
    model_name: str
    id: uuid.UUID = field(default_factory=new_id)
    chunk_prompt_key: str = "chunk_system"
    final_prompt_key: str = "final_system"
    created_at: datetime | None = None


@dataclass
class Job:
    type: JobType
    id: uuid.UUID = field(default_factory=new_id)
    source_id: uuid.UUID | None = None
    status: JobStatus = JobStatus.QUEUED
    progress: int = 0
    message: str | None = None
    error_message: str | None = None
    rq_job_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class Prompt:
    key: str
    label: str
    content: str
    is_default: bool = False
    updated_at: datetime | None = None


@dataclass
class AppSettings:
    llm_base_url: str = "http://localhost:1234/v1"
    llm_api_key: str | None = None
    llm_model_name: str = "qwen3.5-9b"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 8192
    disable_thinking: bool = True
    preferred_languages: list[str] = field(default_factory=lambda: ["en", "en-US", "en-GB"])
    chunk_size: int = 24_000
    chunk_overlap: int = 500
    obsidian_vault_subpath: str = "Sources/YouTube"
    obsidian_auto_export: bool = False
    auth_password_hash: str | None = None
    # YouTube transcript fetches are prone to IP/TLS-fingerprint-based blocking,
    # especially from containerized environments. Routing through a proxy is
    # youtube-transcript-api's own recommended mitigation.
    youtube_proxy_type: str = "none"  # "none" | "generic" | "webshare"
    youtube_proxy_url: str | None = None  # generic: one URL used for both http/https
    webshare_proxy_username: str | None = None
    webshare_proxy_password: str | None = None
