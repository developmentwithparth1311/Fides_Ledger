# VyaparSetu

> **Synthetic-data prototype notice:** VyaparSetu is an offline competition prototype for TechFiesta ’27 (FT-06 — AI-Powered MSME Credit & Business Health Assessment). All demo figures use clearly labelled synthetic data; consent flows are simulated and no live Account Aggregator (AA) or GSTN integration is claimed.

VyaparSetu is an owner-facing financial health and cash-decision copilot that shows what the records support, how complete and consistent that evidence is, and whether a near-term action works across the plausible interpretations of the records.

## Key Documents

- [Project and Implementation Plan](project_plan.md) — source of truth for scope, architecture, data, algorithms, and issues (`#1`–`#26`).
- [ADR-0001: Modular Monolith Architecture](docs/adr/0001-modular-monolith.md) — module boundaries, demo assumptions, and future scale-out path.
- [Third-Party Licenses](THIRD_PARTY.md).

## Repository Layout

```text
vyaparsetu/
├── backend/          # FastAPI modular monolith (uv + pyproject.toml + uv.lock)
├── frontend/         # React + TypeScript + Vite SPA (npm + package-lock.json)
├── docs/adr/         # Architecture Decision Records
├── project_plan.md   # Implementation baseline
└── docker-compose.yml
```

## Prerequisites

- **Python** pinned in `.python-version` (managed via [`uv`](https://docs.astral.sh/uv/))
- **Node.js** pinned in `.nvmrc` (bundled `npm`)
- *(Optional)* Docker & Docker Compose

## Quick Start (Local, Offline-Ready)

### 1. Backend
```bash
cd backend
uv sync --frozen
uv run uvicorn vyaparsetu.main:app --reload --port 8000
```
Health check:
```bash
curl http://localhost:8000/health
```

### 2. Frontend
```bash
cd frontend
npm ci
npm run dev
```
Open `http://localhost:5173`.

### 3. Optional Docker Compose
```bash
docker compose up --build
```

## Offline Reset

To reset local state cleanly without external network calls:
```bash
rm -f backend/vyaparsetu.db backend/vyaparsetu.db-wal backend/vyaparsetu.db-shm
```

## Verification Commands

### Backend
```bash
cd backend
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy src
uv run pytest
```

### Frontend
```bash
cd frontend
npm run typecheck
npm run test
npm run build
```
