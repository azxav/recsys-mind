# Adaptive News Feed Recommender (MIND)

End-to-end recommender scaffold built with `uv`, FastAPI, ClickHouse, Redis Streams, Qdrant, CatBoost, ALS, and VW.

## Quickstart

```bash
cp .env.example .env
uv venv --python 3.11
uv sync --extra dev
docker compose up -d
uv run uvicorn apps.rec_api.main:app --reload
```

## Core Endpoints

- `POST /v1/recommendations/feed`
- `POST /v1/events/impression`
- `POST /v1/events/click`
- `POST /v1/events/engagement`
- `GET /healthz`
- `GET /readyz`
