from fastapi import APIRouter

from apps.rec_api.deps import get_clickhouse

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz")
async def readyz() -> dict[str, str]:
    try:
        _ = get_clickhouse().healthcheck()
    except Exception:
        return {"status": "degraded"}
    return {"status": "ready"}
