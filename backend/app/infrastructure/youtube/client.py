from __future__ import annotations

import re

import requests
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound
from youtube_transcript_api.proxies import GenericProxyConfig, ProxyConfig, WebshareProxyConfig

from app.domain.entities import AppSettings

_PATTERNS = [
    r"(?:youtube\.com/watch\?(?:.*&)?v=)([A-Za-z0-9_-]{11})",
    r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
    r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})",
    r"(?:youtube\.com/embed/)([A-Za-z0-9_-]{11})",
    r"(?:youtube\.com/live/)([A-Za-z0-9_-]{11})",
]


def extract_video_id(url: str) -> str | None:
    """Extract the 11-character video id from common YouTube URL formats."""
    for pattern in _PATTERNS:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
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
        return video_id


def _build_proxy_config(settings: AppSettings) -> ProxyConfig | None:
    if settings.youtube_proxy_type == "webshare":
        if not (settings.webshare_proxy_username and settings.webshare_proxy_password):
            return None
        return WebshareProxyConfig(
            proxy_username=settings.webshare_proxy_username,
            proxy_password=settings.webshare_proxy_password,
        )
    if settings.youtube_proxy_type == "generic":
        if not settings.youtube_proxy_url:
            return None
        return GenericProxyConfig(http_url=settings.youtube_proxy_url, https_url=settings.youtube_proxy_url)
    return None


class YouTubeTranscriptFetcher:
    def fetch(self, video_id: str, languages: list[str], settings: AppSettings) -> str:
        api = YouTubeTranscriptApi(proxy_config=_build_proxy_config(settings))
        try:
            transcript = api.fetch(video_id, languages=languages)
        except NoTranscriptFound:
            transcript_list = api.list(video_id)
            available = list(transcript_list)
            if not available:
                raise
            transcript = available[0].fetch()
        return " ".join(snippet.text.strip() for snippet in transcript if snippet.text.strip())
