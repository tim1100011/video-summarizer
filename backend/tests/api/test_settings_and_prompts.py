def test_read_settings_returns_defaults(client):
    resp = client.get("/api/settings")
    assert resp.status_code == 200
    body = resp.json()
    assert body["llm_model_name"] == "qwen3.5-9b"


def test_update_settings_persists_changes(client):
    current = client.get("/api/settings").json()
    current["llm_base_url"] = "http://localhost:11434/v1"
    current["llm_model_name"] = "llama3"

    resp = client.put("/api/settings", json=current)
    assert resp.status_code == 200
    assert resp.json()["llm_base_url"] == "http://localhost:11434/v1"

    refetched = client.get("/api/settings").json()
    assert refetched["llm_model_name"] == "llama3"


def test_update_settings_rejects_invalid_temperature(client):
    current = client.get("/api/settings").json()
    current["llm_temperature"] = 5.0  # out of the [0, 2] range

    resp = client.put("/api/settings", json=current)
    assert resp.status_code == 422


def test_list_prompts_empty_by_default(client):
    resp = client.get("/api/prompts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_update_and_reset_prompt(client):
    resp = client.put("/api/prompts/chunk_system", json={"label": "Custom", "content": "custom prompt text"})
    assert resp.status_code == 200
    assert resp.json()["content"] == "custom prompt text"

    resp = client.post("/api/prompts/chunk_system/reset")
    assert resp.status_code == 200
    assert "expert analyst" in resp.json()["content"]


def test_reset_unknown_prompt_key_404s(client):
    resp = client.post("/api/prompts/does-not-exist/reset")
    assert resp.status_code == 404
