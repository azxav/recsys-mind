from fastapi import APIRouter

from apps.rec_api.deps import get_event_logger
from apps.rec_api.observability.metrics import EVENT_COUNT
from apps.rec_api.schemas.events import ClickEvent, EngagementEvent, ImpressionEvent

router = APIRouter(prefix="/v1/events", tags=["events"])


@router.post("/impression")
async def log_impression(event: ImpressionEvent) -> dict[str, str]:
    await get_event_logger().log(
        "impression",
        {
            "request_id": event.impression_id,
            "impression_id": event.impression_id,
            "user_id": event.user_id,
            "session_id": event.session_id,
            "news_id": "",
            "shown_news_ids": ",".join(event.shown_news_ids),
            "policy_id": event.policy_id,
            "action": event.action,
            "propensity": event.propensity,
            "dwell_seconds": 0.0,
            "device_type": "unknown",
            "locale": "en-US",
            "timestamp": event.timestamp.isoformat(),
        },
    )
    EVENT_COUNT.labels(event_type="impression").inc()
    return {"status": "ok"}


@router.post("/click")
async def log_click(event: ClickEvent) -> dict[str, str]:
    await get_event_logger().log(
        "click",
        {
            "request_id": event.impression_id,
            "impression_id": event.impression_id,
            "user_id": event.user_id,
            "session_id": event.session_id,
            "news_id": event.news_id,
            "shown_news_ids": "",
            "policy_id": "",
            "action": "",
            "propensity": 1.0,
            "dwell_seconds": 0.0,
            "device_type": "unknown",
            "locale": "en-US",
            "timestamp": event.timestamp.isoformat(),
        },
    )
    EVENT_COUNT.labels(event_type="click").inc()
    return {"status": "ok"}


@router.post("/engagement")
async def log_engagement(event: EngagementEvent) -> dict[str, str]:
    await get_event_logger().log(
        "engagement",
        {
            "request_id": event.impression_id,
            "impression_id": event.impression_id,
            "user_id": event.user_id,
            "session_id": event.session_id,
            "news_id": event.news_id,
            "shown_news_ids": "",
            "policy_id": "",
            "action": "",
            "propensity": 1.0,
            "dwell_seconds": event.dwell_seconds,
            "device_type": "unknown",
            "locale": "en-US",
            "timestamp": event.timestamp.isoformat(),
        },
    )
    EVENT_COUNT.labels(event_type="engagement").inc()
    return {"status": "ok"}
