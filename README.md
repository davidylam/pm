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

## Backend tests

```bash
cd backend
uv sync
uv run pytest
```
