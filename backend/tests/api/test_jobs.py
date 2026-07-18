import uuid

from app.application.use_cases import Dependencies, create_youtube_job


def test_get_job_status(client, api_deps: Dependencies):
    job = create_youtube_job(api_deps, "https://youtu.be/abc", "abc", "My Video", channel=None)

    resp = client.get(f"/api/jobs/{job.id}")

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "queued"
    assert body["progress"] == 0


def test_get_unknown_job_404s(client):
    resp = client.get(f"/api/jobs/{uuid.uuid4()}")
    assert resp.status_code == 404
