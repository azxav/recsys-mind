from __future__ import annotations

import uuid

from fastapi import APIRouter

from apps.rec_api.deps import (
    get_bandit_service,
    get_cache_service,
    get_diversity_service,
    get_event_logger,
    get_ranking_service,
    get_retrieval_service,
)
from apps.rec_api.observability.metrics import REQUEST_COUNT, REQUEST_LATENCY
from apps.rec_api.schemas.recommend import FeedItem, FeedRequest, FeedResponse

router = APIRouter(prefix="/v1/recommendations", tags=["recommendations"])


@router.post("/feed", response_model=FeedResponse)
async def recommend_feed(payload: FeedRequest) -> FeedResponse:
    with REQUEST_LATENCY.time():
        bandit = get_bandit_service()
        action, propensity = bandit.choose_action({"device_type": payload.device_type or "desktop"})
        lambda_div = bandit.lambda_for_action(action)

        user_features = await get_cache_service().get_user_features(payload.user_id)
        candidates = await get_retrieval_service().candidates(payload.user_id, k=max(100, payload.k * 5))
        ranked = get_ranking_service().rank(candidates, user_features)
        diversified = get_diversity_service().rerank_mmr(ranked, k=payload.k, lambda_diversity=lambda_div)

        request_id = str(uuid.uuid4())
        impression_id = str(uuid.uuid4())

        items = [
            FeedItem(
                news_id=item["news_id"],
                score=float(item.get("rank_score", 0.0)),
                reason=f"policy={action},lambda={lambda_div}",
                rank_features=item.get("rank_features", {}),
            )
            for item in diversified
        ]

        await get_event_logger().log(
            "impression",
            {
                "request_id": request_id,
                "impression_id": impression_id,
                "user_id": payload.user_id,
                "session_id": payload.session_id,
                "news_id": "",
                "shown_news_ids": ",".join([item.news_id for item in items]),
                "policy_id": bandit.policy_id,
                "action": action,
                "propensity": propensity,
                "dwell_seconds": 0.0,
                "device_type": payload.device_type or "unknown",
                "locale": payload.locale or "en-US",
                "timestamp": payload.timestamp.isoformat(),
            },
        )
        REQUEST_COUNT.labels(endpoint="feed", status="200").inc()

        return FeedResponse(
            request_id=request_id,
            impression_id=impression_id,
            items=items,
            policy_id=bandit.policy_id,
            action=action,
            propensity=propensity,
        )
