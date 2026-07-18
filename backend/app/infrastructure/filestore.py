from __future__ import annotations

import os
from datetime import datetime

from app.application.text_processing import slugify
from app.domain.entities import Source
from app.infrastructure.config import config


class LocalFileStore:
    """Reads/writes transcript and summary Markdown under the outputs directory."""

    def __init__(self, root: str | None = None) -> None:
        self.root = root or config.outputs_dir
        os.makedirs(os.path.join(self.root, "transcripts"), exist_ok=True)
        os.makedirs(os.path.join(self.root, "summaries"), exist_ok=True)
        os.makedirs(os.path.join(self.root, "uploads"), exist_ok=True)

    def _unique_path(self, directory: str, slug: str, ext: str) -> str:
        path = os.path.join(directory, f"{slug}{ext}")
        if os.path.exists(path):
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            path = os.path.join(directory, f"{slug}-{stamp}{ext}")
        return path

    def save_transcript(self, source: Source, text: str) -> str:
        directory = os.path.join(self.root, "transcripts")
        path = self._unique_path(directory, slugify(source.title), ".md")
        document = (
            f"# {source.title} — Transcript\n\n"
            f"> **Source:** {source.url or source.original_filename or source.id}\n\n---\n\n{text}\n"
        )
        with open(path, "w", encoding="utf-8") as f:
            f.write(document)
        return path

    def save_summary(self, source: Source, markdown: str) -> str:
        directory = os.path.join(self.root, "summaries")
        path = self._unique_path(directory, slugify(source.title), ".md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(markdown)
        return path

    def read(self, file_path: str) -> str:
        with open(file_path, encoding="utf-8") as f:
            return f.read()

    def upload_path(self, filename: str) -> str:
        return os.path.join(self.root, "uploads", filename)
