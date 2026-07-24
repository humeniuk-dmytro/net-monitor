# Network Latency Monitor

[![Live Demo](https://img.shields.io/badge/demo-live-brightgreen)](https://net-monitor-1.onrender.com)
[![CI](https://github.com/humeniuk-dmytro/net-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/humeniuk-dmytro/net-monitor/actions)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

Monitoring service for network latency. Add hosts via the REST API or the built-in
dashboard, and a background scheduler pings them at a fixed interval, stores results
in PostgreSQL and serves per-host history and aggregates (avg / min / max / p95).

## Demo

![Dashboard](docs/dashboard.png)

- Dashboard: https://net-monitor-1.onrender.com
- Swagger UI: https://net-monitor-1.onrender.com/docs

The demo runs on Render's free tier. A scheduled GitHub Actions job keeps it warm,
but if it did fall asleep, the first request takes ~30 s while the instance spins up.

## Features

- CRUD for monitored hosts: `POST/GET/DELETE /api/hosts`
- Background pinger on APScheduler (interval configurable via `PING_INTERVAL_SECONDS`)
- Latency history (`/api/hosts/{id}/latency`) and stats (`/api/hosts/{id}/stats`)
  with avg / min / max / p95 over 1h, 24h or 7d
- Single-page dashboard (vanilla JS + SVG, no build step): live chart, host table
  with up/down status, add/remove hosts
- Alembic migrations applied automatically on startup, with retry while the
  database comes up
- 99% test coverage; CI runs the suite against real PostgreSQL

## Stack

- Python 3.12 · FastAPI · PostgreSQL 16
- SQLAlchemy 2.0 (async) + Alembic
- APScheduler for background pinging
- pytest · ruff · GitHub Actions
- uv for dependency management, Docker Compose for local setup

## Architecture

```
Browser ─ dashboard ──┐
                      ├──► FastAPI ◄──► PostgreSQL
curl / any client ────┘        ▲
                        APScheduler
                     (ping every 30 s)
```

## Quick start

```bash
git clone https://github.com/humeniuk-dmytro/net-monitor
cd net-monitor
cp .env.example .env
docker compose up --build
```

Dashboard at http://localhost:8000, Swagger UI at http://localhost:8000/docs.

For local development without Docker (needs a running Postgres):

```bash
uv sync
uv run alembic upgrade head
uv run uvicorn net_monitor.main:app --reload
```

## API examples

```bash
# Add a host to monitor
curl -X POST http://localhost:8000/api/hosts \
  -H 'Content-Type: application/json' \
  -d '{"hostname": "8.8.8.8"}'

# Latency stats for the last hour
curl 'http://localhost:8000/api/hosts/1/stats?period=1h'

# Raw ping history (up to 1000 records)
curl 'http://localhost:8000/api/hosts/1/latency?limit=100'
```

## Tests

```bash
uv run pytest --cov=src/net_monitor
```

Tests run on in-memory SQLite by default; set `TEST_DATABASE_URL` to point them at
Postgres (CI does this against a `postgres:16` service container).

## Deployment

The live demo is deployed to Render from `render.yaml` (Docker runtime, health
check on `/healthz`). The database is a free Neon Postgres instance; `DATABASE_URL`
and `SYNC_DATABASE_URL` are set as secrets in the Render dashboard. On boot the
container retries `alembic upgrade head` with backoff before starting uvicorn, so
a slow-to-wake database doesn't kill the deploy.

## What I learned

- Async SQLAlchemy runs queries through greenlets, so `coverage` silently loses
  every line after the first `await` unless you set `concurrency = ["greenlet"]`
- `AsyncIOScheduler.shutdown()` is deferred to the next event-loop iteration —
  a test asserting right after the lifespan exits sees it still "running"
- `timestamp` vs `timestamptz` in Postgres, and migrating between them with
  `USING ... AT TIME ZONE 'UTC'` without corrupting existing rows
- Render's free Postgres is deleted after 30 days — the original demo died that
  way; the fix was moving the database to Neon and adding startup retries

## License

MIT
