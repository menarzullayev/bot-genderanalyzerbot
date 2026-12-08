"""HTTP probes on the dashboard (127.0.0.1): /health, /ready, /metrics (0008.22).

The dashboard does not call Telegram, so /ready checks the database only. The Telegram-call
window of 0008.22 applies to the processes that do call Telegram (the analysis run).
"""

from collections.abc import Callable

from flask import Flask, Response, jsonify
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest


def register_probes(app: Flask, db_check: Callable[[], bool]) -> None:
    @app.route("/health")
    def health() -> Response:
        return jsonify({"status": "ok"})

    @app.route("/ready")
    def ready() -> tuple[Response, int]:
        ok = bool(db_check())
        body = {"status": "ready" if ok else "not_ready", "db": ok}
        return jsonify(body), (200 if ok else 503)

    @app.route("/metrics")
    def metrics() -> Response:
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST.split(";")[0])
