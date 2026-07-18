# Video Summarizer

Turn a YouTube link (or an uploaded/recorded audio file) into a structured Markdown
summary using an OpenAI-compatible LLM — fully local by default (e.g. [LM Studio](https://lmstudio.ai/)
serving Qwen), but pointable at any OpenAI-compatible endpoint. Summaries and transcripts
are saved to disk and optionally exported into an Obsidian vault.

The project has two independent entry points:

| | What it is | Where |
|---|---|---|
| **Console script** | A single-file CLI: paste a URL, get a `.md` file in `./outputs/`. No database, no auth, no server. | [`main.py`](main.py) |
| **Web app** | A FastAPI + background-worker service (auth, job tracking, history, configurable prompts/settings, Obsidian export) plus a Next.js frontend. All new feature work happens here. | [`backend/`](backend/), [`frontend/`](frontend/) |

> **Status:** all four planned phases are complete — YouTube-URL, file-upload, and
> screen-recording submission, the summaries list/detail views (with Obsidian export
> and zip download), and settings/prompts are all covered by the frontend. See
> [Roadmap](#roadmap) in `CLAUDE.md` for the phase history.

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

### Frontend (`frontend/`)

Next.js (App Router, TypeScript) + Tailwind + shadcn/ui, talking to the backend entirely
through same-origin `/api/*` requests:

```
frontend/src/
├── app/            login/, record/, summaries/[id]/, settings/ pages + the dashboard at /
├── components/     shadcn/ui primitives (components/ui/) + app components (nav, job status, recording preview)
├── hooks/          use-job.ts — polls GET /api/jobs/{id} every 2s until it's terminal
│                   use-screen-recording.ts — getDisplayMedia + getUserMedia + MediaRecorder
├── lib/            api.ts (typed fetch client), types.ts (mirrors the backend Pydantic schemas)
└── proxy.ts         redirects unauthenticated requests to /login (Next.js 16 renamed
                     `middleware.ts` → `proxy.ts`)
```

Key ideas:

- **No CORS, no cross-origin cookies**: a catch-all route handler
  (`app/api/[...path]/route.ts`) forwards every `/api/*` request to the backend
  (`BACKEND_INTERNAL_URL`, e.g. `http://backend:8000` in Docker), read from `process.env` on
  each request — not a build-time `next.config.ts` `rewrites()`, whose destination gets frozen
  into the standalone build at `npm run build` time and ignores the container's runtime env
  var. The browser only ever talks to its own origin, so the backend's `Set-Cookie` session
  header (forwarded explicitly via `Headers.getSetCookie()`) passes straight through and no
  CORS configuration is needed client-side.
- **`proxy.ts`** only checks whether the session cookie is *present* and redirects to
  `/login` if not — it's a UX convenience, not the security boundary. Real auth is enforced
  by the backend's `require_auth` dependency on every API call.
- **Data fetching** is TanStack Query throughout; `hooks/use-job.ts` is the one bit of
  polling logic (job status), reused by the dashboard's post-submission card and `/record`.
- Component library is Base UI under the hood (this version of `shadcn/ui` moved off Radix),
  so patterns like the delete-confirmation dialog use a `render` prop instead of `asChild`.
- **`/record`** captures the screen (+ system audio, browser/OS-dependent) via
  `getDisplayMedia`, mixes in the microphone via `getUserMedia` and the Web Audio API
  (`AudioContext.createMediaStreamDestination`), and records the result with `MediaRecorder`.
  On stop, the resulting blob is uploaded to `POST /api/summaries/recording` — the same
  handler as file uploads, since the backend only cares about the extracted audio.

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

Brings up Postgres, Redis, the API, the background worker, and the frontend together.

```bash
cp .env.example .env
# edit .env: set ADMIN_PASSWORD and SESSION_SECRET_KEY at minimum
docker-compose up --build
```

- App: `http://localhost:3000` — log in with `ADMIN_PASSWORD`
- API directly: `http://localhost:8000` (interactive docs at `/docs`)
- Transcripts/summaries are written to `./outputs` on the host (bind-mounted)
- Obsidian export target is `./obsidian-vault` on the host (bind-mounted)
- By default the app talks to an LLM server on the **host** machine — point
  `llm_base_url` (via Settings in the UI, or the `/api/settings` endpoint) at wherever
  your OpenAI-compatible server is reachable from inside the containers.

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

### Option D — frontend without Docker

Requires the backend running somewhere reachable (Option C, or the `backend`+`worker`
Docker Compose services on their own).

```bash
cd frontend
npm install
BACKEND_INTERNAL_URL=http://localhost:8000 npm run dev
```

Open `http://localhost:3000`. `app/api/[...path]/route.ts` proxies `/api/*` to
`BACKEND_INTERNAL_URL` (defaults to `http://localhost:8000` if unset), so no CORS setup is
needed.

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
| `BACKEND_INTERNAL_URL` (frontend) | `http://localhost:8000` | Where `app/api/[...path]/route.ts` proxies `/api/*` requests to, read fresh on every request. Set to `http://backend:8000` in Docker Compose. |
| `SESSION_COOKIE_NAME` (frontend) | `vs_session` | Must match the backend's `session_cookie_name` — `proxy.ts` checks for this cookie to redirect unauthenticated users to `/login`. |

LLM connection (base URL, API key, model name, temperature, max tokens), transcript
chunking, preferred caption languages, the YouTube proxy configuration (see below), and
the summarization prompts are **not** env vars — they're stored in the database and
managed via `/api/settings` and `/api/prompts` so they can be changed at runtime without
a redeploy.

### YouTube blocking requests from a containerized deployment

If YouTube summarization fails with an error like *"YouTube is blocking requests from
your IP"* when run through Docker, but the same video works fine via `main.py` run
directly on the host, this is **not** an IP-reputation problem — the container and host
share the same public IP. It's a network-stack-level difference (most likely a TLS
fingerprint difference between the container's Debian/OpenSSL build and the host's)
that gets flagged by YouTube's undocumented transcript API independently of the IP
itself. `network_mode: host` (which would sidestep this) isn't available on Docker
Desktop for Windows/Mac.

The fix is **Settings → YouTube Proxy** in the UI (or `youtube_proxy_type` etc. via
`/api/settings`): route transcript requests through a proxy, which uses a different
network path/TLS stack entirely.

- **Webshare** (recommended) — `youtube-transcript-api`'s own first-class integration:
  automatic IP rotation and retry-on-block from a residential proxy pool. Needs a
  Webshare account (username/password from their dashboard).
- **Generic** — any HTTP/HTTPS proxy URL (`http://user:pass@host:port`), used for both
  protocols.

Leave it set to "None" if you're not seeing this error — most local/self-hosted setups
never hit it.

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

Frontend commands run from `frontend/`:

```bash
# Lint
npm run lint

# Type check
npx tsc --noEmit

# Unit/component tests (Vitest + React Testing Library)
npm run test
npm run test:watch

# Production build sanity check
npm run build

# End-to-end (Playwright); backend is mocked at the network boundary via
# page.route(), so no real backend/DB/LLM is needed
npx playwright install --with-deps chromium   # first time only
npm run test:e2e
```

Frontend test layout:

- **`tests/unit/`** — component/hook tests with Vitest + React Testing Library. `next/navigation`
  and `@/lib/api` are mocked per-test; `tests/unit/test-utils.tsx` wraps components in a
  `QueryClientProvider` for tests that use TanStack Query. `use-screen-recording.test.ts` fakes
  `navigator.mediaDevices`, `MediaStream`, `AudioContext`, and `MediaRecorder` entirely (jsdom
  has none of them) to test the recording hook's state machine without a real browser.
- **`tests/e2e/`** — Playwright, driving a real browser against `next dev` with every
  `/api/*` call intercepted and fulfilled via `page.route()` (fixture data, no live backend).
  There's no e2e test for `/record`: real screen/microphone capture isn't available in a
  headless CI runner, so that flow is covered by the unit tests above plus manual verification
  (`docker compose up`, then actually record a short clip in a browser).

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs both the `backend` and
`frontend` jobs — lint, type check, and the full test suite for each (backend against real
Postgres/Redis service containers with `JOB_QUEUE_MODE=sync`; frontend's e2e job against a
mocked backend) — on every push and pull request.

---

## Deployment

- **`backend/Dockerfile`** is a multi-stage build: a shared `base` stage, then `api`
  (runs `alembic upgrade head` then `uvicorn`) and `worker` (runs
  `python -m app.worker.entrypoint`) targets. `docker-compose.yml` builds both from the
  same context with different `target:` values.
- **`frontend/Dockerfile`** is a multi-stage build (`deps` → `builder` → `runner`) producing
  a minimal image around Next.js's `output: "standalone"` build (`node server.js`, not
  `next start` — standalone and `next start` are mutually exclusive).
- **`.github/workflows/publish.yml`** builds and pushes all three images —
  `ghcr.io/<owner>/video-summarizer-backend`, `-worker`, and `-frontend` — on pushes to
  `main` (after CI succeeds) and on `v*.*.*` tags, tagged by branch, commit SHA, and semver.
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
