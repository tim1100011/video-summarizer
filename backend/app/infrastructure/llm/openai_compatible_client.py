from __future__ import annotations

from openai import OpenAI

from app.domain.entities import AppSettings


class OpenAICompatibleLLMClient:
    """Talks to any OpenAI-compatible chat completions endpoint (LM Studio, Ollama, vLLM, ...)."""

    def _client(self, settings: AppSettings) -> OpenAI:
        return OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key or "not-needed")

    def check_connection(self, settings: AppSettings) -> bool:
        try:
            self._client(settings).models.list()
            return True
        except Exception:
            return False

    def complete(self, system: str, user: str, settings: AppSettings) -> str:
        if settings.disable_thinking:
            # Qwen 3.x soft switch: appending /no_think skips the thinking phase.
            # Harmless no-op for models that don't recognize it.
            user = user + "\n\n/no_think"

        response = self._client(settings).chat.completions.create(
            model=settings.llm_model_name,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        choice = response.choices[0]
        raw = choice.message.content or ""
        if not raw.strip():
            raw = getattr(choice.message, "reasoning_content", None) or ""
        return raw
