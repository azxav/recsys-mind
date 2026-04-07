# Architecture

- API: FastAPI with retrieval -> ranking -> diversity -> bandit pipeline.
- Ingestion: Redis Streams (`XADD`) and consumer (`XREADGROUP`) into ClickHouse.
- Storage: ClickHouse events + aggregates, Postgres metadata, Qdrant vectors.
- Training: ETL, embeddings, ALS, CatBoost ranker, VW bandit scripts.
