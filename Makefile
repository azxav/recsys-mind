.PHONY: setup infra-up infra-down api consumer test lint fmt download-data train-ranker train-cf train-bandit

setup:
	uv venv --python 3.11
	uv sync --extra dev

infra-up:
	docker compose up -d

infra-down:
	docker compose down

api:
	uv run uvicorn apps.rec_api.main:app --host 0.0.0.0 --port 8000 --reload

consumer:
	uv run python -m apps.stream_consumer.main

download-data:
	uv run python scripts/download_mind.py --dataset small

train-ranker:
	uv run python pipelines/training/train_ranker_catboost.py

train-cf:
	uv run python pipelines/training/train_cf_implicit.py

train-bandit:
	uv run python pipelines/training/train_bandit_vw.py

test:
	uv run pytest -q

lint:
	uv run ruff check .

fmt:
	uv run ruff format .
