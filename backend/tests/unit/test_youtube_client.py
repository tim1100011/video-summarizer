import pytest

from app.infrastructure.youtube.client import extract_video_id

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
