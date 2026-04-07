SELECT
  toStartOfHour(timestamp) AS hour,
  news_id,
  countIf(event_type = 'impression') AS impressions,
  countIf(event_type = 'click') AS clicks,
  sumIf(dwell_seconds, event_type = 'engagement') AS dwell_sum
FROM events_feed
GROUP BY hour, news_id;
