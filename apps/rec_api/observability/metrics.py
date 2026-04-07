from prometheus_client import Counter, Histogram

REQUEST_LATENCY = Histogram(
    "rec_api_request_latency_seconds", "Latency for feed endpoint", buckets=(0.01, 0.02, 0.05, 0.1, 0.2, 1.0)
)

REQUEST_COUNT = Counter(
    "rec_api_requests_total", "Request count", labelnames=("endpoint", "status")
)

EVENT_COUNT = Counter(
    "rec_api_events_total", "Logged events", labelnames=("event_type",)
)
