"""Pure text utilities shared by summarization use cases. No I/O, no framework deps."""
from __future__ import annotations

import re


def slugify(title: str, max_length: int = 60) -> str:
    """Turn a title into a safe filename."""
    slug = title.lower()
    slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    slug = slug[:max_length].rstrip("-")
    return slug or "summary"


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into chunks on sentence-ish boundaries where possible."""
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            window = text[start:end]
            break_at = max(window.rfind(". "), window.rfind("? "), window.rfind("! "))
            if break_at == -1:
                break_at = window.rfind(" ")
            if break_at > chunk_size * 0.5:
                end = start + break_at + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def strip_thinking(text: str) -> str:
    """Remove <think>...</think> blocks emitted by reasoning models.

    Also handles an unclosed <think> tag (model truncated mid-thought): in
    that case everything after it is reasoning, not answer.
    """
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    if "<think>" in text:
        text = text.split("<think>")[0]
    return text.strip()
