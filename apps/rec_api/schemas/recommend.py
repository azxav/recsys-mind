from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class FeedRequest(BaseModel):
    user_id: str
    session_id: str
    timestamp: datetime
    k: int = Field(default=20, ge=1, le=100)
    device_type: Optional[str] = Field(default=None)
    locale: Optional[str] = "en-US"
    experiment_id: Optional[str] = None
    variant: Optional[str] = None


class FeedItem(BaseModel):
    news_id: str
    score: float
    reason: Optional[str] = None
    rank_features: Optional[Dict[str, float]] = None


class FeedResponse(BaseModel):
    request_id: str
    impression_id: str
    items: List[FeedItem]
    policy_id: str
    action: str
    propensity: float = Field(ge=0.0, le=1.0)
