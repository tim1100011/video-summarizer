from __future__ import annotations

from functools import lru_cache

from faster_whisper import WhisperModel


@lru_cache(maxsize=1)
def _get_model(model_size: str = "base", compute_type: str = "int8") -> WhisperModel:
    return WhisperModel(model_size, compute_type=compute_type)


class FasterWhisperTranscriber:
    def __init__(self, model_size: str = "base", compute_type: str = "int8") -> None:
        self.model_size = model_size
        self.compute_type = compute_type

    def transcribe(self, file_path: str) -> str:
        model = _get_model(self.model_size, self.compute_type)
        segments, _info = model.transcribe(file_path, vad_filter=True)
        return " ".join(segment.text.strip() for segment in segments if segment.text.strip())
