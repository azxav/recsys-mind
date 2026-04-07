from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

import clickhouse_connect


class ClickHouseClient:
    def __init__(self, host: str, port: int, username: str, password: str, database: str) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.database = database
        self.client = None
        self._connect()

    def _connect(self) -> None:
        try:
            self.client = clickhouse_connect.get_client(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                database=self.database,
            )
        except Exception:
            self.client = None

    def _ensure_client(self) -> bool:
        if self.client is None:
            self._connect()
        return self.client is not None

    def healthcheck(self) -> bool:
        if not self._ensure_client():
            return False
        result = self.client.query("SELECT 1")
        return result.first_item == 1

    def fetch_trending(self, k: int = 100) -> List[Dict[str, Any]]:
        if not self._ensure_client():
            return []
        rows = self.client.query(
            """
            SELECT news_id, sum(clicks) AS clicks, sum(impressions) AS impressions
            FROM agg_news_trending_1h
            WHERE hour >= now() - INTERVAL 24 HOUR
            GROUP BY news_id
            ORDER BY clicks DESC, impressions DESC
            LIMIT %(k)s
            """,
            parameters={"k": k},
        ).result_rows
        return [
            {"news_id": row[0], "clicks": float(row[1]), "impressions": float(row[2])}
            for row in rows
        ]

    def insert_events(self, rows: List[Dict[str, Any]]) -> None:
        if not rows:
            return
        if not self._ensure_client():
            raise ConnectionError("ClickHouse unavailable")
        columns = [
            "timestamp",
            "event_type",
            "request_id",
            "impression_id",
            "user_id",
            "session_id",
            "news_id",
            "shown_news_ids",
            "policy_id",
            "action",
            "propensity",
            "dwell_seconds",
            "device_type",
            "locale",
        ]
        data = []
        for row in rows:
            ts = row.get("timestamp")
            if isinstance(ts, str):
                ts = ts.replace("Z", "+00:00")
                ts = datetime.fromisoformat(ts)
            data.append(
                [
                    ts,
                    str(row.get("event_type", "")),
                    str(row.get("request_id", "")),
                    str(row.get("impression_id", "")),
                    str(row.get("user_id", "")),
                    str(row.get("session_id", "")),
                    str(row.get("news_id", "")),
                    list(row.get("shown_news_ids", [])),
                    str(row.get("policy_id", "")),
                    str(row.get("action", "")),
                    float(row.get("propensity", 1.0)),
                    float(row.get("dwell_seconds", 0.0)),
                    str(row.get("device_type", "unknown")),
                    str(row.get("locale", "en-US")),
                ]
            )
        self.client.insert("events_feed", data, column_names=columns)
