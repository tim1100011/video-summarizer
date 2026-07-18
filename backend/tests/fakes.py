"""In-memory fakes for every domain port. Used by application and API tests so
none of them need a real Postgres/Redis/LLM/whisper instance."""
from __future__ import annotations

import uuid

from app.domain.entities import AppSettings, Job, Prompt, Source, Summary, Transcript


class FakeSourceRepository:
    def __init__(self) -> None:
        self._items: dict[uuid.UUID, Source] = {}

    def add(self, source: Source) -> Source:
        self._items[source.id] = source
        return source

    def get(self, source_id: uuid.UUID) -> Source | None:
        return self._items.get(source_id)

    def list(self, limit: int = 50, offset: int = 0, search: str | None = None) -> list[Source]:
        items = list(self._items.values())
        if search:
            items = [s for s in items if search.lower() in s.title.lower()]
        return items[offset : offset + limit]

    def delete(self, source_id: uuid.UUID) -> None:
        self._items.pop(source_id, None)


class FakeTranscriptRepository:
    def __init__(self) -> None:
        self._by_source: dict[uuid.UUID, Transcript] = {}

    def add(self, transcript: Transcript) -> Transcript:
        self._by_source[transcript.source_id] = transcript
        return transcript

    def get_by_source(self, source_id: uuid.UUID) -> Transcript | None:
        return self._by_source.get(source_id)


class FakeSummaryRepository:
    def __init__(self) -> None:
        self._items: dict[uuid.UUID, Summary] = {}

    def add(self, summary: Summary) -> Summary:
        self._items[summary.id] = summary
        return summary

    def get(self, summary_id: uuid.UUID) -> Summary | None:
        return self._items.get(summary_id)

    def get_by_source(self, source_id: uuid.UUID) -> Summary | None:
        for s in self._items.values():
            if s.source_id == source_id:
                return s
        return None

    def list(self, limit: int = 50, offset: int = 0, search: str | None = None) -> list[Summary]:
        return list(self._items.values())[offset : offset + limit]

    def delete(self, summary_id: uuid.UUID) -> None:
        self._items.pop(summary_id, None)


class FakeJobRepository:
    def __init__(self) -> None:
        self._items: dict[uuid.UUID, Job] = {}

    def add(self, job: Job) -> Job:
        self._items[job.id] = job
        return job

    def get(self, job_id: uuid.UUID) -> Job | None:
        return self._items.get(job_id)

    def update(self, job: Job) -> Job:
        self._items[job.id] = job
        return job


class FakePromptRepository:
    def __init__(self) -> None:
        self._items: dict[str, Prompt] = {}

    def get(self, key: str) -> Prompt | None:
        return self._items.get(key)

    def list(self) -> list[Prompt]:
        return list(self._items.values())

    def upsert(self, prompt: Prompt) -> Prompt:
        self._items[prompt.key] = prompt
        return prompt


class FakeSettingsRepository:
    def __init__(self, settings: AppSettings | None = None) -> None:
        self._settings = settings or AppSettings()

    def get(self) -> AppSettings:
        return self._settings

    def update(self, settings: AppSettings) -> AppSettings:
        self._settings = settings
        return self._settings


class FakeLLMClient:
    def __init__(self, response: str = "## Overview\nfake summary") -> None:
        self.response = response
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, user: str, settings: AppSettings) -> str:
        self.calls.append((system, user))
        return self.response

    def check_connection(self, settings: AppSettings) -> bool:
        return True


class FailingLLMClient:
    def complete(self, system: str, user: str, settings: AppSettings) -> str:
        raise RuntimeError("LLM unreachable")

    def check_connection(self, settings: AppSettings) -> bool:
        return False


class FakeYoutubeTranscriptFetcher:
    def __init__(self, text: str = "this is a fake transcript") -> None:
        self.text = text

    def fetch(self, video_id: str, languages: list[str], settings: AppSettings) -> str:
        return self.text


class FakeAudioTranscriber:
    def __init__(self, text: str = "this is a fake audio transcript") -> None:
        self.text = text

    def transcribe(self, file_path: str) -> str:
        return self.text


class FakeFileStore:
    def __init__(self) -> None:
        self._files: dict[str, str] = {}
        self._counter = 0

    def save_transcript(self, source: Source, text: str) -> str:
        self._counter += 1
        path = f"/fake/transcripts/{source.id}-{self._counter}.md"
        self._files[path] = text
        return path

    def save_summary(self, source: Source, markdown: str) -> str:
        self._counter += 1
        path = f"/fake/summaries/{source.id}-{self._counter}.md"
        self._files[path] = markdown
        return path

    def read(self, file_path: str) -> str:
        return self._files[file_path]


class FakeObsidianExporter:
    def __init__(self) -> None:
        self.exported: list[tuple[Source, Summary, Transcript]] = []

    def export(self, source: Source, summary: Summary, transcript: Transcript, settings: AppSettings) -> None:
        self.exported.append((source, summary, transcript))


class FakeJobQueue:
    """Runs the job synchronously, in-process, instead of via RQ/Redis."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple]] = []

    def enqueue(self, func_path: str, *args, job_id: str | None = None) -> str:
        self.calls.append((func_path, args))
        return job_id or "fake-job"
