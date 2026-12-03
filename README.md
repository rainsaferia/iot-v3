# ZORIVA IoT AI Harness

AI-powered IoT Dashboard Builder & Reusable AI Harness Runtime (FastAPI + Pydantic AI + PostgreSQL + MQTT + Next.js).

## Documentation Suite (`docs/`)

See [docs/00-master-index-and-alignment.md](docs/00-master-index-and-alignment.md) for the complete specification index and canonical architectural alignment (Doc 00–10).

## Quick Start (Local Docker Compose)

```powershell
Copy-Item .env.example .env
docker compose -f infra/docker-compose.yml up -d --build
docker compose -f infra/docker-compose.yml exec backend alembic upgrade head
docker compose -f infra/docker-compose.yml exec backend python -m app.cli seed-catalog
docker compose -f infra/docker-compose.yml exec backend python -m app.cli seed-demo
```

- Backend API & Swagger: `http://localhost:8000/docs`
- Backend Health: `http://localhost:8000/health`
- Frontend: `http://localhost:3000`
