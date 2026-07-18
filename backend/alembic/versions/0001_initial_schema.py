"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-07-17
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CHUNK_PROMPT = (
    "You are an expert analyst. You will receive a portion of a video transcript. "
    "Extract the key points, insights, arguments, facts, and any actionable advice "
    "from this portion. Be faithful to the content — do not invent anything. "
    "Respond with concise bullet points."
)
FINAL_PROMPT = (
    "You are an expert analyst and writer. You will receive notes extracted from "
    "a video transcript. Write a well-structured Markdown summary of the video "
    "containing:\n"
    "1. A one-paragraph overview (## Overview)\n"
    "2. The main insights as a bulleted list (## Main Insights)\n"
    "3. Key takeaways / actionable points if present (## Key Takeaways)\n"
    "Do NOT include a top-level title — it will be added automatically. "
    "Be faithful to the source material and do not invent information."
)


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("url", sa.String(1000), nullable=True),
        sa.Column("external_id", sa.String(64), nullable=True),
        sa.Column("channel", sa.String(300), nullable=True),
        sa.Column("original_filename", sa.String(500), nullable=True),
        sa.Column("duration_seconds", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "transcripts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sources.id"), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("char_count", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "summaries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sources.id"), nullable=False),
        sa.Column("transcript_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("transcripts.id"), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("model_name", sa.String(200), nullable=False),
        sa.Column("chunk_prompt_key", sa.String(100), nullable=False, server_default="chunk_system"),
        sa.Column("final_prompt_key", sa.String(100), nullable=False, server_default="final_system"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("type", sa.String(30), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sources.id"), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("progress", sa.Integer, nullable=False, server_default="0"),
        sa.Column("message", sa.String(500), nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("rq_job_id", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "prompts",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("label", sa.String(200), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("is_default", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "app_settings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("llm_base_url", sa.String(500), nullable=False, server_default="http://localhost:1234/v1"),
        sa.Column("llm_api_key", sa.String(500), nullable=True),
        sa.Column("llm_model_name", sa.String(200), nullable=False, server_default="qwen3.5-9b"),
        sa.Column("llm_temperature", sa.Float, nullable=False, server_default="0.3"),
        sa.Column("llm_max_tokens", sa.Integer, nullable=False, server_default="8192"),
        sa.Column("disable_thinking", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("preferred_languages", sa.String(200), nullable=False, server_default="en,en-US,en-GB"),
        sa.Column("chunk_size", sa.Integer, nullable=False, server_default="24000"),
        sa.Column("chunk_overlap", sa.Integer, nullable=False, server_default="500"),
        sa.Column("obsidian_vault_subpath", sa.String(300), nullable=False, server_default="Sources/YouTube"),
        sa.Column("obsidian_auto_export", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("auth_password_hash", sa.String(300), nullable=True),
    )

    prompts_table = sa.table(
        "prompts",
        sa.column("key", sa.String),
        sa.column("label", sa.String),
        sa.column("content", sa.Text),
        sa.column("is_default", sa.Boolean),
        sa.column("updated_at", sa.DateTime),
    )
    now = datetime.now(timezone.utc)
    op.bulk_insert(
        prompts_table,
        [
            {
                "key": "chunk_system",
                "label": "Chunk notes extraction prompt",
                "content": CHUNK_PROMPT,
                "is_default": True,
                "updated_at": now,
            },
            {
                "key": "final_system",
                "label": "Final summary writing prompt",
                "content": FINAL_PROMPT,
                "is_default": True,
                "updated_at": now,
            },
        ],
    )

    op.execute("INSERT INTO app_settings (id) VALUES (1)")


def downgrade() -> None:
    op.drop_table("app_settings")
    op.drop_table("prompts")
    op.drop_table("jobs")
    op.drop_table("summaries")
    op.drop_table("transcripts")
    op.drop_table("sources")
