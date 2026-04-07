from __future__ import annotations

from typing import Any, Dict, List

from apps.rec_api.clients.clickhouse_client import ClickHouseClient


def insert_batch(clickhouse: ClickHouseClient, rows: List[Dict[str, Any]]) -> None:
    clickhouse.insert_events(rows)
