import pytest
from youtube_transcript_api.proxies import GenericProxyConfig, WebshareProxyConfig

from app.domain.entities import AppSettings
from app.infrastructure.youtube.client import _build_proxy_config, extract_video_id

VALID_ID = "dQw4w9WgXcQ"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={VALID_ID}",
        f"https://www.youtube.com/watch?list=abc&v={VALID_ID}",
        f"https://youtu.be/{VALID_ID}",
        f"https://www.youtube.com/shorts/{VALID_ID}",
        f"https://www.youtube.com/embed/{VALID_ID}",
        f"https://www.youtube.com/live/{VALID_ID}",
        VALID_ID,
    ],
)
def test_extracts_id_from_common_url_formats(url):
    assert extract_video_id(url) == VALID_ID


def test_returns_none_for_unrecognized_url():
    assert extract_video_id("https://example.com/not-a-video") is None


class TestBuildProxyConfig:
    def test_none_type_returns_no_proxy(self):
        assert _build_proxy_config(AppSettings(youtube_proxy_type="none")) is None

    def test_generic_without_url_returns_no_proxy(self):
        assert _build_proxy_config(AppSettings(youtube_proxy_type="generic", youtube_proxy_url=None)) is None

    def test_generic_with_url_builds_generic_proxy_config(self):
        settings = AppSettings(youtube_proxy_type="generic", youtube_proxy_url="http://user:pass@proxy:8080")
        config = _build_proxy_config(settings)
        assert isinstance(config, GenericProxyConfig)
        assert config.http_url == "http://user:pass@proxy:8080"
        assert config.https_url == "http://user:pass@proxy:8080"

    def test_webshare_without_credentials_returns_no_proxy(self):
        settings = AppSettings(youtube_proxy_type="webshare", webshare_proxy_username=None)
        assert _build_proxy_config(settings) is None

    def test_webshare_with_credentials_builds_webshare_proxy_config(self):
        settings = AppSettings(
            youtube_proxy_type="webshare",
            webshare_proxy_username="wsuser",
            webshare_proxy_password="wspass",
        )
        config = _build_proxy_config(settings)
        assert isinstance(config, WebshareProxyConfig)
