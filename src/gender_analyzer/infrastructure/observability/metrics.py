"""Prometheus metrics for the dashboard. Labels: route name and status code only (0008.22)."""

from prometheus_client import Counter

REQUESTS = Counter(
    "gender_dashboard_requests_total",
    "Dashboard requests, by route and status",
    ["route", "status"],
)
