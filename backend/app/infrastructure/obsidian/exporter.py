from __future__ import annotations

import os
from datetime import datetime

from app.application.text_processing import slugify
from app.domain.entities import AppSettings, Source, Summary, Transcript
from app.infrastructure.config import config
from app.infrastructure.filestore import LocalFileStore


class ObsidianVaultExporter:
    """Writes a one-way copy of a summary (+ companion transcript note) into a
    bind-mounted Obsidian vault folder, with YAML frontmatter for search/Dataview.

    The vault ROOT is fixed at compose time (docker-compose bind mount); only the
    subfolder inside it is configurable via settings.
    """

    def __init__(self, vault_root: str | None = None, file_store: LocalFileStore | None = None) -> None:
        self.vault_root = vault_root or config.obsidian_vault_dir
        self.file_store = file_store or LocalFileStore()

    def export(self, source: Source, summary: Summary, transcript: Transcript, settings: AppSettings) -> None:
        subdir = os.path.join(self.vault_root, settings.obsidian_vault_subpath)
        transcripts_dir = os.path.join(subdir, "Transcripts")
        os.makedirs(subdir, exist_ok=True)
        os.makedirs(transcripts_dir, exist_ok=True)

        slug = slugify(source.title)
        summary_md = self.file_store.read(summary.file_path)
        transcript_text = self.file_store.read(transcript.file_path)

        date = (source.created_at or datetime.now()).strftime("%Y-%m-%d")
        frontmatter = (
            "---\n"
            f'title: "{source.title}"\n'
            f"source: {source.url or source.original_filename or ''}\n"
            f"channel: {source.channel or ''}\n"
            f"date: {date}\n"
            "tags: [youtube-summary]\n"
            "---\n\n"
        )

        transcript_note_name = f"{slug}"
        summary_body = frontmatter + summary_md + f"\n\n[[Transcripts/{transcript_note_name}]]\n"
        transcript_body = frontmatter + transcript_text

        with open(os.path.join(subdir, f"{slug}.md"), "w", encoding="utf-8") as f:
            f.write(summary_body)
        with open(os.path.join(transcripts_dir, f"{transcript_note_name}.md"), "w", encoding="utf-8") as f:
            f.write(transcript_body)
