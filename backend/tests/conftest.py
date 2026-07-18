from __future__ import annotations

import pytest

from app.application.use_cases import Dependencies
from tests.fakes import (
    FakeAudioTranscriber,
    FakeFileStore,
    FakeJobRepository,
    FakeLLMClient,
    FakeObsidianExporter,
    FakePromptRepository,
    FakeSettingsRepository,
    FakeSourceRepository,
    FakeSummaryRepository,
    FakeTranscriptRepository,
    FakeYoutubeTranscriptFetcher,
)


@pytest.fixture
def deps() -> Dependencies:
    return Dependencies(
        sources=FakeSourceRepository(),
        transcripts=FakeTranscriptRepository(),
        summaries=FakeSummaryRepository(),
        jobs=FakeJobRepository(),
        prompts=FakePromptRepository(),
        settings=FakeSettingsRepository(),
        llm=FakeLLMClient(),
        youtube_fetcher=FakeYoutubeTranscriptFetcher(),
        audio_transcriber=FakeAudioTranscriber(),
        file_store=FakeFileStore(),
        obsidian_exporter=FakeObsidianExporter(),
    )
