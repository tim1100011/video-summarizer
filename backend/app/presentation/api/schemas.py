from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    password: str


class SettingsSchema(BaseModel):
    llm_base_url: str
    llm_api_key: str | None = None
    llm_model_name: str
    llm_temperature: float = Field(ge=0, le=2)
    llm_max_tokens: int = Field(gt=0)
    disable_thinking: bool
    preferred_languages: list[str]
    chunk_size: int
    chunk_overlap: int
    obsidian_vault_subpath: str
    obsidian_auto_export: bool
    youtube_proxy_type: Literal["none", "generic", "webshare"] = "none"
    youtube_proxy_url: str | None = None
    webshare_proxy_username: str | None = None
    webshare_proxy_password: str | None = None


class PromptSchema(BaseModel):
    key: str
    label: str
    content: str
    is_default: bool
    updated_at: datetime | None = None


class PromptUpdateRequest(BaseModel):
    label: str
    content: str


class YoutubeSubmitRequest(BaseModel):
    url: str


class JobSchema(BaseModel):
    id: uuid.UUID
    type: str
    status: str
    progress: int
    message: str | None = None
    error_message: str | None = None


class SourceSchema(BaseModel):
    id: uuid.UUID
    title: str
    type: str
    url: str | None = None
    channel: str | None = None
    duration_seconds: float | None = None
    created_at: datetime | None = None


class SummarySchema(BaseModel):
    id: uuid.UUID
    source: SourceSchema
    model_name: str
    created_at: datetime | None = None


class SummaryDetailSchema(SummarySchema):
    summary_markdown: str
    transcript_text: str
