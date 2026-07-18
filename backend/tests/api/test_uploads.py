import io

from app.infrastructure.config import config
from app.presentation.api.routers import summaries as summaries_router


def _stub_extract_audio(monkeypatch):
    """Replace the real ffmpeg call with a no-op so these tests don't need
    ffmpeg installed and stay focused on the endpoint's own file handling."""

    def fake_extract_audio(input_path: str, output_path: str) -> None:
        with open(output_path, "wb") as f:
            f.write(b"fake wav data")

    monkeypatch.setattr(summaries_router, "extract_audio", fake_extract_audio)


def test_submit_upload_with_normal_filename(client, job_queue, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "outputs_dir", str(tmp_path))
    _stub_extract_audio(monkeypatch)

    resp = client.post(
        "/api/summaries/upload",
        files={"file": ("clip.mp4", io.BytesIO(b"fake video bytes"), "video/mp4")},
    )

    assert resp.status_code == 200
    assert resp.json()["status"] == "queued"
    assert job_queue.calls[0][0] == "app.worker.jobs:run_upload_job"


def test_submit_recording_with_slashes_and_colons_in_filename_does_not_crash(client, tmp_path, monkeypatch):
    """Regression test: a browser's default recording filename can look like
    "Recording 7/18/2026, 6:58:37 PM.webm" (from Date.toLocaleString()). The
    backend must never use a client-provided filename directly to build a
    filesystem path — see `_submit_file` in `presentation/api/routers/summaries.py`.
    """
    monkeypatch.setattr(config, "outputs_dir", str(tmp_path))
    _stub_extract_audio(monkeypatch)

    unsafe_name = "Recording 7/18/2026, 6:58:37 PM.webm"
    resp = client.post(
        "/api/summaries/recording",
        files={"file": (unsafe_name, io.BytesIO(b"fake webm bytes"), "video/webm")},
    )

    assert resp.status_code == 200
    assert resp.json()["status"] == "queued"


def test_submit_upload_with_path_traversal_filename_stays_inside_uploads_dir(client, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "outputs_dir", str(tmp_path))
    _stub_extract_audio(monkeypatch)

    resp = client.post(
        "/api/summaries/upload",
        files={"file": ("../../etc/passwd", io.BytesIO(b"data"), "application/octet-stream")},
    )

    assert resp.status_code == 200
    uploads_dir = tmp_path / "uploads"
    written_files = list(uploads_dir.glob("*"))
    assert written_files, "expected the uploaded file to land in outputs_dir/uploads"
    for f in written_files:
        assert f.parent == uploads_dir
    # Nothing should have escaped to a real /etc/passwd-shaped path.
    assert not any("etc" in str(f) for f in tmp_path.rglob("*"))


def test_submit_upload_with_no_extension_does_not_crash(client, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "outputs_dir", str(tmp_path))
    _stub_extract_audio(monkeypatch)

    resp = client.post(
        "/api/summaries/upload",
        files={"file": ("noextension", io.BytesIO(b"data"), "application/octet-stream")},
    )

    assert resp.status_code == 200
