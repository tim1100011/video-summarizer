from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@postgres:5432/video_summarizer"
    redis_url: str = "redis://redis:6379/0"
    outputs_dir: str = "/data/outputs"
    obsidian_vault_dir: str = "/data/obsidian-vault"
    session_secret_key: str = "change-me-in-production"
    session_cookie_name: str = "vs_session"
    admin_password: str = "changeme"
    job_queue_mode: str = "rq"  # "rq" or "sync" (sync is used in tests / no-worker setups)
    whisper_model_size: str = "base"


config = Config()
