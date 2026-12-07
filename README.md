# CSC336 DevOps Assignment 3 — Flask Guestbook + Jenkins CI/CD

A small Flask guestbook / notes app backed by PostgreSQL, containerised
with Docker, tested with Selenium, and deployed by a declarative Jenkins
pipeline. Course: CSC336 (DevOps), COMSATS. Due: 10 December 2026.

## What it is

- **App** (`app/`): Flask + SQLAlchemy guestbook. `GET /` lists notes,
  `POST /add` adds one. Runs under gunicorn on port 5000.
  Database comes from the `DATABASE_URL` env var (PostgreSQL in
  deployment; SQLite only as a local smoke-test fallback).
- **Tests** (`tests/`): pytest + Selenium (headless Chrome). Two tests:
  home page loads with the guestbook heading/list, and a note added
  through the form appears in the list. Base URL from `APP_URL`.
- **Pipeline** (`Jenkinsfile`): Lint → Build → Deploy → Test, plus an
  email notification on every run.

## Run locally (no Docker needed for a smoke test)

```bash
pip install -r app/requirements.txt
DATABASE_URL=sqlite:////tmp/csc336-test.db python app/app.py
# open http://localhost:5000
```

With Docker (reference topology, `docker-compose.yml`):

```bash
docker compose up --build
# app on http://localhost:5000, Postgres 16 on the csc336net network
```

## Pipeline stages (Jenkins, `agent any`)

| Stage | What happens |
|---|---|
| **Lint** | `flake8 app/` → `lint-report.txt`, archived as an artifact. The build fails **only** on syntax errors (`E9xx`); style warnings are reported, not blocking. |
| **Build** | `pip install -r app/requirements.txt` and `python -m compileall app/` — both must succeed. |
| **Deploy** | Creates Docker network `csc336net` if missing; removes old `csc336-db` / `csc336-app` containers; runs `postgres:16` as `csc336-db` (user/password/db = `guestbook`); builds `csc336-app` and runs it on `csc336net` with `DATABASE_URL=postgresql://guestbook:guestbook@csc336-db:5432/guestbook`, published on host port 5000; verified with `curl --retry` against `http://localhost:5000`. |
| **Test** | Builds `csc336-tests`, runs it on `csc336net` with `APP_URL=http://csc336-app:5000` (tests hit the deployed container, not the Jenkins host). Results published via `junit 'reports/report.xml'` and archived. |
| **post / always** | `emailext` to `zohaibtariq963@gmail.com`, subject `CSC336 Pipeline #<n> - <status>`, body with build number, status and build URL, `reports/report.xml` attached. |

The pipeline is auto-triggered on GitHub pushes (`triggers { githubPush() }`
— the repo webhook must point at `<jenkins-url>/github-webhook/`).
