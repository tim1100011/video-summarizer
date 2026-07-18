"""Shared map-reduce summarization pipeline used by every summarize-* use case."""
from __future__ import annotations

from app.application.text_processing import chunk_text, strip_thinking
from app.domain.entities import AppSettings
from app.domain.ports import LLMClient, PromptRepository

DEFAULT_CHUNK_PROMPT = (
    "You are an expert analyst. You will receive a portion of a video transcript. "
    "Extract the key points, insights, arguments, facts, and any actionable advice "
    "from this portion. Be faithful to the content — do not invent anything. "
    "Respond with concise bullet points."
)

DEFAULT_FINAL_PROMPT = (
    "You are an expert analyst and writer. You will receive notes extracted from "
    "a video transcript. Write a well-structured Markdown summary of the video "
    "containing:\n"
    "1. A one-paragraph overview (## Overview)\n"
    "2. The main insights as a bulleted list (## Main Insights)\n"
    "3. Key takeaways / actionable points if present (## Key Takeaways)\n"
    "Do NOT include a top-level title — it will be added automatically. "
    "Be faithful to the source material and do not invent information."
)


def _prompt_content(prompts: PromptRepository, key: str, default: str) -> str:
    prompt = prompts.get(key)
    return prompt.content if prompt else default


def summarize_transcript(
    llm: LLMClient,
    prompts: PromptRepository,
    settings: AppSettings,
    transcript: str,
    title: str,
) -> str:
    chunk_prompt = _prompt_content(prompts, "chunk_system", DEFAULT_CHUNK_PROMPT)
    final_prompt = _prompt_content(prompts, "final_system", DEFAULT_FINAL_PROMPT)

    chunks = chunk_text(transcript, settings.chunk_size, settings.chunk_overlap)

    if len(chunks) == 1:
        return _complete(llm, final_prompt, f'Video title: "{title}"\n\nTranscript:\n{chunks[0]}', settings)

    notes = []
    for i, chunk in enumerate(chunks, 1):
        note = _complete(
            llm,
            chunk_prompt,
            f'Video title: "{title}"\nTranscript portion {i} of {len(chunks)}:\n\n{chunk}',
            settings,
        )
        notes.append(f"### Notes from part {i}\n{note}")

    combined = "\n\n".join(notes)
    return _complete(
        llm,
        final_prompt,
        f'Video title: "{title}"\n\nExtracted notes from the full video:\n\n{combined}',
        settings,
    )


def _complete(llm: LLMClient, system: str, user: str, settings: AppSettings) -> str:
    raw = llm.complete(system, user, settings)
    result = strip_thinking(raw)
    if not result:
        raise RuntimeError(
            "Model returned an empty answer. Likely causes: the entire token "
            "budget was spent on 'thinking', or the context window is too small "
            "for the transcript chunk."
        )
    return result
