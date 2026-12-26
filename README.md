# Project Management MVP

A Kanban board with an AI sidebar. Runs locally in Docker.

## Start

Requires Docker.

- Mac / Linux: `./scripts/start.sh`
- Windows (PowerShell): `.\scripts\start.ps1`

Open http://localhost:8000

## Stop

- Mac / Linux: `./scripts/stop.sh`
- Windows (PowerShell): `.\scripts\stop.ps1`

## Frontend tests

```bash
cd frontend
npm install
npm run test:unit
npm run test:e2e   # starts its own dev server
```

With the container running, `E2E_BASE_URL=http://localhost:8000 npx playwright test` runs the e2e tests against it.

## Backend tests

```bash
cd backend
uv sync
uv run pytest
```
