from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings

from apps.rec_api.clients.clickhouse_client import ClickHouseClient
from apps.rec_api.clients.mlflow_client import MLflowRegistryClient
from apps.rec_api.clients.qdrant_client import QdrantVectorClient
from apps.rec_api.clients.redis_client import RedisClient
from apps.rec_api.services.bandit import BanditService
from apps.rec_api.services.caching import FeatureCacheService
from apps.rec_api.services.diversity import DiversityService
from apps.rec_api.services.event_logger import EventLoggerService
from apps.rec_api.services.ranking import RankingService
from apps.rec_api.services.retrieval import RetrievalService


class Settings(BaseSettings):
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    redis_url: str = "redis://localhost:6379/0"
    clickhouse_host: str = "localhost"
    clickhouse_port: int = 8123
    clickhouse_user: str = "default"
    clickhouse_password: str = ""
    clickhouse_database: str = "default"

    qdrant_url: str = "http://localhost:6333"
    mlflow_tracking_uri: str = "http://localhost:5000"

    stream_key: str = "recsys:events"
    stream_group: str = "ch-consumers"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


@lru_cache(maxsize=1)
def get_redis() -> RedisClient:
    return RedisClient(get_settings().redis_url)


@lru_cache(maxsize=1)
def get_clickhouse() -> ClickHouseClient:
    s = get_settings()
    return ClickHouseClient(
        host=s.clickhouse_host,
        port=s.clickhouse_port,
        username=s.clickhouse_user,
        password=s.clickhouse_password,
        database=s.clickhouse_database,
    )


@lru_cache(maxsize=1)
def get_qdrant() -> QdrantVectorClient:
    client = QdrantVectorClient(get_settings().qdrant_url)
    try:
        client.ensure_collection()
    except Exception:
        pass
    return client


@lru_cache(maxsize=1)
def get_mlflow() -> MLflowRegistryClient:
    return MLflowRegistryClient(get_settings().mlflow_tracking_uri)


@lru_cache(maxsize=1)
def get_cache_service() -> FeatureCacheService:
    return FeatureCacheService(get_redis())


@lru_cache(maxsize=1)
def get_retrieval_service() -> RetrievalService:
    return RetrievalService(get_qdrant(), get_clickhouse())


@lru_cache(maxsize=1)
def get_ranking_service() -> RankingService:
    return RankingService()


@lru_cache(maxsize=1)
def get_diversity_service() -> DiversityService:
    return DiversityService()


@lru_cache(maxsize=1)
def get_bandit_service() -> BanditService:
    return BanditService(epsilon=0.05)


@lru_cache(maxsize=1)
def get_event_logger() -> EventLoggerService:
    settings = get_settings()
    return EventLoggerService(get_redis(), settings.stream_key)
