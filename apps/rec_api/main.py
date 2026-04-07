from fastapi import FastAPI
from prometheus_client import make_asgi_app

from apps.rec_api.observability.logging import configure_logging
from apps.rec_api.routers.events import router as events_router
from apps.rec_api.routers.health import router as health_router
from apps.rec_api.routers.recommend import router as recommend_router

configure_logging()

app = FastAPI(title="Adaptive News Feed Recommender")
app.include_router(health_router)
app.include_router(recommend_router)
app.include_router(events_router)
app.mount("/metrics", make_asgi_app())
