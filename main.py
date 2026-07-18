#!/usr/bin/env python3
"""
YouTube Video Summarizer — fully local via LM Studio
=====================================================
Console tool: paste a YouTube link, get a Markdown summary with the
main insights saved to ./outputs/<video-title>.md

Requirements:
    pip install youtube-transcript-api openai requests

LM Studio setup:
    1. Load your Qwen 3.5 9B model
    2. Start the local server (default: http://localhost:1234)
"""

import os
import re
import sys
import requests
from datetime import datetime

from openai import OpenAI
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
LM_STUDIO_URL = "http://localhost:1234/v1"
MODEL_NAME = "qwen3.5-9b"          # adjust to the exact id shown in LM Studio
OUTPUT_DIR = "./outputs"

# Rough character budget per chunk. Qwen 3.5 handles long contexts well,
# but chunking keeps quality high and avoids overflowing smaller settings.
# ~24,000 chars ≈ ~6,000 tokens of transcript per request.
CHUNK_SIZE = 24_000
CHUNK_OVERLAP = 500

TEMPERATURE = 0.3
MAX_TOKENS = 8192          # generous: thinking models may use many tokens internally

# Qwen 3.x supports a soft switch to disable its internal "thinking" phase.
# Thinking is unnecessary for summarization and can eat the whole token
# budget, producing an EMPTY summary. Keep this True unless you know
# you want reasoning traces.
DISABLE_THINKING = True

PREFERRED_LANGUAGES = ["en", "en-US", "en-GB"]  # falls back to any available


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def extract_video_id(url: str) -> str | None:
    """Extract the 11-character video id from common YouTube URL formats."""
    patterns = [
        r"(?:youtube\.com/watch\?(?:.*&)?v=)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/embed/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/live/)([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    # Bare video id pasted directly
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url.strip()):
        return url.strip()
    return None


def get_video_title(video_id: str) -> str:
    """Fetch the video title via YouTube's public oEmbed endpoint (no API key)."""
    try:
        resp = requests.get(
            "https://www.youtube.com/oembed",
            params={"url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json().get("title", video_id)
    except Exception:
        return video_id  # graceful fallback


def slugify(title: str, max_length: int = 60) -> str:
    """Turn a video title into a safe filename."""
    slug = title.lower()
    slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    slug = slug[:max_length].rstrip("-")
    return slug or "youtube-summary"


def fetch_transcript(video_id: str) -> str:
    """Fetch and join the transcript text for a video."""
    api = YouTubeTranscriptApi()
    try:
        transcript = api.fetch(video_id, languages=PREFERRED_LANGUAGES)
    except NoTranscriptFound:
        # No preferred-language transcript: take whatever exists
        transcript_list = api.list(video_id)
        available = list(transcript_list)
        if not available:
            raise
        transcript = available[0].fetch()
    return " ".join(snippet.text.strip() for snippet in transcript if snippet.text.strip())


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into chunks on sentence-ish boundaries where possible."""
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            # Try to break at the last sentence end or space within the chunk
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
    """Remove <think>...</think> blocks that reasoning models like Qwen 3.5 may emit.

    Also handles an UNCLOSED <think> tag (model truncated mid-thought):
    in that case everything after it is reasoning, not answer."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    if "<think>" in text:  # unclosed block — drop it entirely
        text = text.split("<think>")[0]
    return text.strip()


# ---------------------------------------------------------------------------
# LLM interaction
# ---------------------------------------------------------------------------
def make_client() -> OpenAI:
    return OpenAI(base_url=LM_STUDIO_URL, api_key="lm-studio")


def check_server(client: OpenAI) -> bool:
    try:
        client.models.list()
        return True
    except Exception:
        return False


def llm_complete(client: OpenAI, system: str, user: str) -> str:
    if DISABLE_THINKING:
        # Qwen 3.x soft switch: appending /no_think skips the thinking phase
        user = user + "\n\n/no_think"

    response = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    choice = response.choices[0]
    raw = choice.message.content or ""

    # Some LM Studio versions put reasoning in a separate field and may leave
    # content empty if generation was cut off during thinking.
    if not raw.strip():
        raw = getattr(choice.message, "reasoning_content", None) or ""

    if choice.finish_reason == "length":
        print("      [!] Warning: model output was truncated (hit max_tokens).")
        print("          Consider raising MAX_TOKENS or the context length in LM Studio.")

    result = strip_thinking(raw)
    if not result:
        raise RuntimeError(
            "Model returned an empty answer. Likely causes: the entire token "
            "budget was spent on 'thinking', or the context window in LM Studio "
            "is too small for the transcript chunk. Try raising the context "
            "length in LM Studio and keep DISABLE_THINKING = True."
        )
    return result


CHUNK_SYSTEM_PROMPT = (
    "You are an expert analyst. You will receive a portion of a YouTube video "
    "transcript. Extract the key points, insights, arguments, facts, and any "
    "actionable advice from this portion. Be faithful to the content — do not "
    "invent anything. Respond with concise bullet points."
)

FINAL_SYSTEM_PROMPT = (
    "You are an expert analyst and writer. You will receive notes extracted from "
    "a YouTube video transcript. Write a well-structured Markdown summary of the "
    "video containing:\n"
    "1. A one-paragraph overview (## Overview)\n"
    "2. The main insights as a bulleted list (## Main Insights)\n"
    "3. Key takeaways / actionable points if present (## Key Takeaways)\n"
    "Do NOT include a top-level title — it will be added automatically. "
    "Be faithful to the source material and do not invent information."
)


def summarize_transcript(client: OpenAI, transcript: str, title: str) -> str:
    chunks = chunk_text(transcript)

    if len(chunks) == 1:
        print("  → Transcript fits in a single pass. Summarizing...")
        return llm_complete(
            client,
            FINAL_SYSTEM_PROMPT,
            f'Video title: "{title}"\n\nTranscript:\n{chunks[0]}',
        )

    # Map step: extract notes from each chunk
    print(f"  → Transcript split into {len(chunks)} chunks (map-reduce mode).")
    notes = []
    for i, chunk in enumerate(chunks, 1):
        print(f"  → Processing chunk {i}/{len(chunks)}...")
        note = llm_complete(
            client,
            CHUNK_SYSTEM_PROMPT,
            f'Video title: "{title}"\nTranscript portion {i} of {len(chunks)}:\n\n{chunk}',
        )
        notes.append(f"### Notes from part {i}\n{note}")

    # Reduce step: combine notes into the final summary
    print("  → Combining notes into final summary...")
    combined = "\n\n".join(notes)
    return llm_complete(
        client,
        FINAL_SYSTEM_PROMPT,
        f'Video title: "{title}"\n\nExtracted notes from the full video:\n\n{combined}',
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 60)
    print("  YouTube Video Summarizer  (local · LM Studio · Qwen 3.5)")
    print("=" * 60)

    client = make_client()
    if not check_server(client):
        print(f"\n[!] Could not reach LM Studio at {LM_STUDIO_URL}")
        print("    Make sure the local server is running and a model is loaded.")
        sys.exit(1)

    url = input("\nEnter YouTube video URL: ").strip()
    if not url:
        print("[!] No URL entered. Exiting.")
        sys.exit(1)

    video_id = extract_video_id(url)
    if not video_id:
        print("[!] Could not recognize a YouTube video id in that URL.")
        sys.exit(1)

    print(f"\n[1/4] Fetching video info for id: {video_id}")
    title = get_video_title(video_id)
    print(f"      Title: {title}")

    print("[2/4] Fetching transcript...")
    try:
        transcript = fetch_transcript(video_id)
    except TranscriptsDisabled:
        print("[!] Transcripts are disabled for this video.")
        print("    Tip: videos without captions need local audio transcription")
        print("    (e.g. yt-dlp + faster-whisper) — not included in this script.")
        sys.exit(1)
    except (NoTranscriptFound, VideoUnavailable) as e:
        print(f"[!] Could not fetch a transcript: {e.__class__.__name__}")
        sys.exit(1)
    except Exception as e:
        print(f"[!] Unexpected error fetching transcript: {e}")
        sys.exit(1)

    if not transcript:
        print("[!] Transcript was empty.")
        sys.exit(1)
    print(f"      Transcript length: {len(transcript):,} characters")

    print("[3/4] Summarizing with local model...")
    try:
        summary = summarize_transcript(client, transcript, title)
    except Exception as e:
        print(f"[!] LLM request failed: {e}")
        print("    Check that the model id matches LM Studio and the server is up.")
        sys.exit(1)

    print("[4/4] Saving result...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = f"{slugify(title)}.md"
    filepath = os.path.join(OUTPUT_DIR, filename)

    # Avoid overwriting an existing summary
    if os.path.exists(filepath):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        filepath = os.path.join(OUTPUT_DIR, f"{slugify(title)}-{stamp}.md")

    document = (
        f"# {title}\n\n"
        f"> **Source:** https://www.youtube.com/watch?v={video_id}  \n"
        f"> **Summarized:** {datetime.now().strftime('%Y-%m-%d %H:%M')}  \n"
        f"> **Model:** {MODEL_NAME} (local via LM Studio)\n\n"
        f"---\n\n"
        f"{summary}\n"
    )

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(document)

    print(f"\n✓ Done! Summary saved to: {filepath}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user.")
        sys.exit(0)