# Video Summarizer

Turn a YouTube link (or an uploaded/recorded audio file) into a structured Markdown
summary using an OpenAI-compatible LLM — fully local by default (e.g. [LM Studio](https://lmstudio.ai/)
serving Qwen), but pointable at any OpenAI-compatible endpoint. Summaries and transcripts
are saved to disk and optionally exported into an Obsidian vault.

The project has two independent entry points:

| | What it is | Where |
|---|---|---|
| **Console script** | A single-file CLI: paste a URL, get a `.md` file in `./outputs/`. No database, no auth, no server. | [`main.py`](main.py) |
| **Web app** | A FastAPI + background-worker service with auth, job tracking, history, configurable prompts/settings, and Obsidian export. All new feature work happens here. | [`backend/`](backend/) |

> **Status:** the web app's backend is functional and tested; the companion Next.js
> frontend has not landed yet (the `frontend` CI job is present but disabled). Until
> then, drive the backend via its REST API (see [API overview](#api-overview)) or
> interactive docs at `/docs`.

---

## Table of contents

- [Architecture](#architecture)
- [Quick start](#quick-start)
  - [Option A — console script](#option-a--console-script)
  - [Option B — full web app (Docker Compose)](#option-b--full-web-app-docker-compose)
  - [Option C — backend without Docker](#option-c--backend-without-docker)
- [Configuration](#configuration)
- [API overview](#api-overview)
- [Testing](#testing)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

---

## Architecture

### Console script (`main.py`)

Straight-line pipeline, no persistence:

```
YouTube URL → extract video id → fetch transcript (youtube-transcript-api)
            → chunk long transcripts → summarize each chunk (map)
            → combine into one Markdown summary (reduce)
            → write ./outputs/<slug>.md
```

Talks to an OpenAI-compatible endpoint (default: LM Studio at `localhost:1234`) via the
`openai` Python client.

### Web app (`backend/`)

Hexagonal / ports-and-adapters architecture — dependencies only point inward, so the
core logic has no framework imports and is fully testable in isolation:

```
backend/app/
├── domain/           entities.py   — framework-free dataclasses & enums
│                     ports.py      — Protocols for every infrastructure capability
├── application/      use_cases.py              — orchestrates ports via a Dependencies bundle
│                     summarization_pipeline.py  — map-reduce chunking/summarizing
│                     text_processing.py
├── infrastructure/   SQLAlchemy repositories, OpenAI-compatible LLM client,
│                     YouTube transcript fetcher, faster-whisper transcriber,
│                     Obsidian exporter, RQ/sync job queue, session auth
├── presentation/     FastAPI routers (auth, settings, prompts, summaries, jobs) + schemas
└── worker/           RQ entrypoint and job wrapper functions
```

Key ideas:

- **`domain/ports.py`** defines every infrastructure capability (repositories, `LLMClient`,
  `TranscriptFetcher`, `AudioTranscriber`, `FileStore`, `ObsidianExporter`, `JobQueue`) as a
  `typing.Protocol`. `application/` code depends only on these — never on concrete
  SQLAlchemy/OpenAI/faster-whisper classes — which is what makes use cases testable with
  in-memory fakes.
- **`infrastructure/dependency_factory.py`** (`build_dependencies(db)`) is the single place
  where concrete adapters are wired up. Both the API process
  (`presentation/api/deps.py::get_dependencies`) and the worker process call it.
- **Two processes share the same use-case code**: the API process (FastAPI, enqueues jobs)
  and the worker process (`app/worker/entrypoint.py`, an RQ worker running `run_*_job`
  functions from `worker/jobs.py`). The worker opens its own DB session per job. Setting
  `JOB_QUEUE_MODE=sync` runs jobs inline in the API process instead — no Redis/worker needed,
  used in CI and for quick local testing.
- **Job pipeline**: submitting a YouTube URL / upload / recording creates a `Source` + `Job`
  row, then a queued function fetches the transcript or transcribes the audio, runs the
  shared summarization pipeline, saves the transcript + summary to disk, optionally exports
  to Obsidian, and updates `Job.status`/`progress` throughout. Recording jobs reuse the
  upload pipeline once audio is extracted.
- **Auth** is a single shared password (`ADMIN_PASSWORD`, bcrypt-hashed, bootstrapped into
  the DB on first login) plus a signed, timed session cookie — there's no per-user model,
  by design (this is a personal/self-hosted tool).
- **Settings and prompts are runtime-configurable and DB-backed**, not just env vars — the
  LLM base URL/model/temperature, transcript chunk size, preferred caption languages, and
  the chunk/final summarization prompts can all be changed through the API without a
  redeploy.

---

## Quick start

### Option A — console script

No database, no Docker — just a local LLM server.

```bash
pip install youtube-transcript-api openai requests
```

1. Load a model in [LM Studio](https://lmstudio.ai/) (default expected id: `qwen3.5-9b`)
   and start its local server (default `http://localhost:1234`).
2. Run:
   ```bash
   python main.py
   ```
3. Paste a YouTube URL when prompted. The summary is written to `./outputs/<video-title>.md`.

Adjust `LM_STUDIO_URL`, `MODEL_NAME`, `CHUNK_SIZE`, etc. at the top of [`main.py`](main.py) if needed.

### Option B — full web app (Docker Compose)

Brings up Postgres, Redis, the API, and the background worker together.

```bash
cp .env.example .env
# edit .env: set ADMIN_PASSWORD and SESSION_SECRET_KEY at minimum
docker-compose up --build
```

- API: `http://localhost:8000` (interactive docs at `/docs`)
- Transcripts/summaries are written to `./outputs` on the host (bind-mounted)
- Obsidian export target is `./obsidian-vault` on the host (bind-mounted)
- By default the app talks to an LLM server on the **host** machine — point
  `llm_base_url` (via the `/api/settings` endpoint) at wherever your OpenAI-compatible
  server is reachable from inside the containers.

### Option C — backend without Docker

Requires a running Postgres and Redis (or `JOB_QUEUE_MODE=sync` to skip Redis entirely).

```bash
cd backend
pip install -e ".[dev]"
cp ../.env.example .env   # or export the vars directly

# apply migrations
alembic upgrade head

# run the API
uvicorn app.main:app --reload

# in a second terminal, run the worker (skip this if JOB_QUEUE_MODE=sync)
python -m app.worker.entrypoint
```

---

## Configuration

Environment variables (see [`.env.example`](.env.example) and
[`backend/app/infrastructure/config.py`](backend/app/infrastructure/config.py)):

| Variable | Default | Purpose |
|---|---|---|
| `ADMIN_PASSWORD` | `changeme` | Shared password for logging into the web app. Bootstrapped (hashed) into the DB on first login — changing it later requires updating the stored hash, not just the env var. |
| `SESSION_SECRET_KEY` | `change-me-in-production` | Signs session cookies. Generate with `openssl rand -hex 32`. |
| `JOB_QUEUE_MODE` | `rq` | `rq` (default, needs the worker + Redis) or `sync` (runs jobs inline in the API process — no worker/Redis needed). |
| `WHISPER_MODEL_SIZE` | `base` | faster-whisper model size for transcribing uploads/recordings: `tiny`, `base`, `small`, `medium`, `large-v3`. |
| `DATABASE_URL` | postgres in docker-compose | SQLAlchemy connection string. |
| `REDIS_URL` | redis in docker-compose | Used by the RQ job queue. |

LLM connection (base URL, API key, model name, temperature, max tokens), transcript
chunking, preferred caption languages, and the summarization prompts are **not** env
vars — they're stored in the database and managed via `/api/settings` and `/api/prompts`
so they can be changed at runtime without a redeploy.

---

## API overview

All routes except `/api/auth/login` and `/api/health` require a valid session cookie.
Full interactive documentation (request/response schemas) is available at `/docs` once
the API is running.

| Method & path | Purpose |
|---|---|
| `POST /api/auth/login` | Log in with the shared password; sets a session cookie. |
| `POST /api/auth/logout` | Clear the session cookie. |
| `GET/PUT /api/settings` | Read/update LLM connection, chunking, and export settings. |
| `GET /api/prompts` | List the chunk/final summarization prompts. |
| `PUT /api/prompts/{key}` | Update a prompt's content. |
| `POST /api/prompts/{key}/reset` | Reset a prompt to its default text. |
| `POST /api/summaries/youtube` | Submit a YouTube URL; returns a `Job`. |
| `POST /api/summaries/upload` | Upload an audio/video file to summarize; returns a `Job`. |
| `POST /api/summaries/recording` | Same as `upload`, for browser-recorded audio; returns a `Job`. |
| `GET /api/summaries` | List saved summaries (paginated, searchable). |
| `GET /api/summaries/{id}` | Full summary detail, including transcript text. |
| `DELETE /api/summaries/{id}` | Delete a summary. |
| `POST /api/summaries/{id}/export/obsidian` | Export a summary into the configured Obsidian vault. |
| `GET /api/summaries/export/zip` | Download summaries (+ transcripts) as a zip. |
| `GET /api/jobs/{id}` | Poll a job's status/progress. |
| `GET /api/health` | Unauthenticated health check. |

---

## Testing

All commands run from `backend/` (a `.venv` is expected there — see
[Option C](#option-c--backend-without-docker) to set one up).

```bash
# Lint
ruff check app tests

# Type check
mypy app --ignore-missing-imports

# Full test suite with coverage
pytest -q --cov=app --cov-report=term-missing

# A single file or test
pytest tests/unit/test_use_cases.py
pytest tests/unit/test_use_cases.py::test_name -q
```

Test layout:

- **`tests/unit/`** and **`tests/api/`** — run against in-memory fakes (see
  `tests/fakes.py`, one fake per port in `domain/ports.py`) and, for API tests, a
  `TestClient` with auth/dependencies overridden. No external services required.
- **`tests/integration/`** — exercises the real SQLAlchemy repositories against Postgres.
  Skipped automatically unless `TEST_DATABASE_URL` is set.
- **`tests/api/conftest.py`** also has a separate `auth_client` / `sqlite_session_factory`
  fixture pair for exercising the real login/session flow against an in-memory SQLite DB.

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs lint, type check, and the
full test suite (with `JOB_QUEUE_MODE=sync` against real Postgres/Redis service containers)
on every push and pull request.

---

## Deployment

- **`backend/Dockerfile`** is a multi-stage build: a shared `base` stage, then `api`
  (runs `alembic upgrade head` then `uvicorn`) and `worker` (runs
  `python -m app.worker.entrypoint`) targets. `docker-compose.yml` builds both from the
  same context with different `target:` values.
- **`.github/workflows/publish.yml`** builds and pushes both images to
  `ghcr.io/<owner>/video-summarizer-backend` and `ghcr.io/<owner>/video-summarizer-worker`
  on pushes to `main` (after CI succeeds) and on `v*.*.*` tags, tagged by branch, commit
  SHA, and semver.
- For a self-hosted deployment: provide Postgres and Redis (or set `JOB_QUEUE_MODE=sync`
  to drop Redis and run jobs inline — fine for low-traffic personal use, not recommended
  once you have concurrent uploads), set `ADMIN_PASSWORD` and `SESSION_SECRET_KEY`, mount
  persistent volumes for `/data/outputs` and `/data/obsidian-vault`, and point the app's
  LLM settings (via `/api/settings`) at a reachable OpenAI-compatible endpoint.

---

## Contributing

1. Fork the repo and create a feature branch off `main`.
2. Set up the backend (see [Option C](#option-c--backend-without-docker)) with dev
   dependencies: `pip install -e ".[dev]"`.
3. Make your change. Match the existing architecture — application code (`application/`)
   should only depend on `domain/ports.py` Protocols, never on concrete infrastructure
   classes; new infrastructure adapters get wired up in
   `infrastructure/dependency_factory.py`.
4. Before opening a PR, run the same checks CI runs, from `backend/`:
   ```bash
   ruff check app tests
   mypy app --ignore-missing-imports
   pytest -q --cov=app --cov-report=term-missing
   ```
5. Add or update tests alongside your change — unit tests against the fakes in
   `tests/fakes.py` for use-case logic, API tests for new/changed routes, and integration
   tests only when a change touches real repository/SQLAlchemy behavior.
6. Open a pull request describing the change and why it's needed. Keep PRs focused —
   the CI workflow (lint, type check, tests) must pass before merge.

If you're adding a new external capability (another LLM provider, another transcription
backend, etc.), define it as a `Protocol` in `domain/ports.py` first, implement it under
`infrastructure/`, and wire it into `dependency_factory.py` — that keeps `application/`
and `tests/unit/` free of any dependency on the concrete implementation.

---

## License

[MIT](LICENSE)
