#!/usr/bin/env bash
set -euo pipefail
mlflow server \
  --host 0.0.0.0 \
  --port 5000 \
  --backend-store-uri "${POSTGRES_DSN:-postgresql://postgres:postgres@postgres:5432/recsys}" \
  --default-artifact-root /mlruns
