from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class ImpressionEvent(BaseModel):
    impression_id: str
    user_id: str
    session_id: str
    timestamp: datetime
    shown_news_ids: List[str]
    policy_id: str
    action: str
    propensity: float = Field(ge=0.0, le=1.0)


class ClickEvent(BaseModel):
    impression_id: str
    user_id: str
    session_id: str
    timestamp: datetime
    news_id: str


class EngagementEvent(BaseModel):
    impression_id: str
    user_id: str
    session_id: str
    timestamp: datetime
    news_id: str
    dwell_seconds: float = Field(ge=0.0)
