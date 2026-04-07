from datetime import datetime

from apps.rec_api.schemas.recommend import FeedRequest


def test_feed_request_schema() -> None:
    req = FeedRequest(user_id="u1", session_id="s1", timestamp=datetime.utcnow(), k=10)
    assert req.k == 10
