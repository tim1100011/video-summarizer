from __future__ import annotations

import subprocess


def extract_audio(input_path: str, output_path: str) -> None:
    """Extract a mono 16kHz WAV track from a video/audio file via ffmpeg (required by Whisper)."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", input_path,
            "-ac", "1", "-ar", "16000", "-vn",
            output_path,
        ],
        check=True,
        capture_output=True,
    )
