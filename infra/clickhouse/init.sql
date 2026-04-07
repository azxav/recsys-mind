CREATE TABLE IF NOT EXISTS events_feed
(
  event_date Date DEFAULT toDate(timestamp),
  timestamp DateTime64(3),
  event_type LowCardinality(String),
  request_id String,
  impression_id String,
  user_id String,
  session_id String,
  news_id String,
  shown_news_ids Array(String),
  policy_id LowCardinality(String),
  action LowCardinality(String),
  propensity Float32,
  dwell_seconds Float32,
  device_type LowCardinality(String),
  locale LowCardinality(String)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_date)
ORDER BY (event_date, event_type, user_id, impression_id)
TTL event_date + INTERVAL 90 DAY;

CREATE TABLE IF NOT EXISTS agg_news_trending_1h
(
  hour DateTime,
  news_id String,
  impressions UInt64,
  clicks UInt64,
  dwell_sum Float64
)
ENGINE = SummingMergeTree
PARTITION BY toYYYYMMDD(hour)
ORDER BY (hour, news_id);

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_trending_1h
TO agg_news_trending_1h AS
SELECT
  toStartOfHour(timestamp) AS hour,
  news_id,
  countIf(event_type = 'impression') AS impressions,
  countIf(event_type = 'click') AS clicks,
  sumIf(dwell_seconds, event_type = 'engagement') AS dwell_sum
FROM events_feed
GROUP BY hour, news_id;
