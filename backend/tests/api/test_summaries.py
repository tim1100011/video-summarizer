from app.application.use_cases import Dependencies, create_youtube_job, run_youtube_summary_job


def test_submit_youtube_creates_queued_job_and_enqueues_worker(client, job_queue):
    resp = client.post("/api/summaries/youtube", json={"url": "https://youtu.be/dQw4w9WgXcQ"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "queued"
    assert job_queue.calls[0][0] == "app.worker.jobs:run_youtube_job"


def test_submit_youtube_rejects_unrecognized_url(client):
    resp = client.post("/api/summaries/youtube", json={"url": "https://example.com/not-a-video"})
    assert resp.status_code == 400


def test_list_and_get_and_delete_summary(client, api_deps: Dependencies):
    job = create_youtube_job(api_deps, "https://youtu.be/abc", "abc", "My Video", channel=None)
    run_youtube_summary_job(api_deps, job.id)
    summary = api_deps.summaries.get_by_source(job.source_id)

    list_resp = client.get("/api/summaries")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    detail_resp = client.get(f"/api/summaries/{summary.id}")
    assert detail_resp.status_code == 200
    assert "fake summary" in detail_resp.json()["summary_markdown"]

    delete_resp = client.delete(f"/api/summaries/{summary.id}")
    assert delete_resp.status_code == 204
    assert client.get(f"/api/summaries/{summary.id}").status_code == 404


def test_export_to_obsidian(client, api_deps: Dependencies):
    job = create_youtube_job(api_deps, "https://youtu.be/abc", "abc", "My Video", channel=None)
    run_youtube_summary_job(api_deps, job.id)
    summary = api_deps.summaries.get_by_source(job.source_id)

    resp = client.post(f"/api/summaries/{summary.id}/export/obsidian")
    assert resp.status_code == 204
    assert len(api_deps.obsidian_exporter.exported) == 1


def test_download_zip(client, api_deps: Dependencies):
    job = create_youtube_job(api_deps, "https://youtu.be/abc", "abc", "My Video", channel=None)
    run_youtube_summary_job(api_deps, job.id)

    resp = client.get("/api/summaries/export/zip")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/zip"
