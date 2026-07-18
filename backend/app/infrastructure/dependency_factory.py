from __future__ import annotations

from sqlalchemy.orm import Session

from app.application.use_cases import Dependencies
from app.infrastructure.config import config
from app.infrastructure.filestore import LocalFileStore
from app.infrastructure.llm.openai_compatible_client import OpenAICompatibleLLMClient
from app.infrastructure.obsidian.exporter import ObsidianVaultExporter
from app.infrastructure.persistence.repositories import (
    SqlAlchemyJobRepository,
    SqlAlchemyPromptRepository,
    SqlAlchemySettingsRepository,
    SqlAlchemySourceRepository,
    SqlAlchemySummaryRepository,
    SqlAlchemyTranscriptRepository,
)
from app.infrastructure.transcription.whisper_transcriber import FasterWhisperTranscriber
from app.infrastructure.youtube.client import YouTubeTranscriptFetcher


def build_dependencies(db: Session) -> Dependencies:
    file_store = LocalFileStore()
    return Dependencies(
        sources=SqlAlchemySourceRepository(db),
        transcripts=SqlAlchemyTranscriptRepository(db),
        summaries=SqlAlchemySummaryRepository(db),
        jobs=SqlAlchemyJobRepository(db),
        prompts=SqlAlchemyPromptRepository(db),
        settings=SqlAlchemySettingsRepository(db),
        llm=OpenAICompatibleLLMClient(),
        youtube_fetcher=YouTubeTranscriptFetcher(),
        audio_transcriber=FasterWhisperTranscriber(model_size=config.whisper_model_size),
        file_store=file_store,
        obsidian_exporter=ObsidianVaultExporter(file_store=file_store),
    )
