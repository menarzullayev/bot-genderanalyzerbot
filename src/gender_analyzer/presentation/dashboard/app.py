import os
from collections.abc import Mapping

from flask import Flask, Response, jsonify, render_template, request

from gender_analyzer.infrastructure.database import db
from gender_analyzer.infrastructure.observability import metrics as dashboard_metrics
from gender_analyzer.infrastructure.observability import minute
from gender_analyzer.infrastructure.observability.context_wsgi import WSGIRequestLogContext
from gender_analyzer.infrastructure.observability.logging import configure_logging
from gender_analyzer.infrastructure.observability.probes import register_probes

app = Flask(__name__)
# Flask types wsgi_app as a method, so mypy refuses a plain assignment.
WSGI_ATTR = "wsgi_app"
setattr(app, WSGI_ATTR, WSGIRequestLogContext(getattr(app, WSGI_ATTR)))


def debug_from_env(env: Mapping[str, str]) -> bool:
    """Werkzeug debugger allows code execution in the browser: off unless explicitly enabled."""
    return env.get("GENDER_DASHBOARD_DEBUG", "").strip().lower() in ("1", "true", "yes", "on")


def _db_ok() -> bool:
    try:
        db.ping()
    except Exception:
        return False
    return True


register_probes(app, _db_ok)


@app.after_request
def _count(response: Response) -> Response:
    dashboard_metrics.REQUESTS.labels(
        route=request.endpoint or "unknown", status=str(response.status_code)
    ).inc()
    return response


@app.route("/")
def index() -> str:
    chats = db.get_all_chats()
    return render_template("index.html", chats=chats)


@app.route("/api/stats/<chat_id>")
def get_stats(chat_id: str) -> Response:
    stats = db.get_stats(int(chat_id))
    return jsonify(stats)


@app.route("/api/members/<chat_id>")
def get_members(chat_id: str) -> Response:
    search = request.args.get("search", "")
    gender = request.args.get("gender", "All")
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 50))
    offset = (page - 1) * limit

    cid = int(chat_id)
    members = db.get_members_paginated(cid, search, gender, offset, limit)
    total = db.get_total_count(cid, search, gender)

    return jsonify(
        {"members": members, "total": total, "page": page, "pages": (total + limit - 1) // limit}
    )


def run_dashboard(env: Mapping[str, str]) -> None:
    """Serve on 127.0.0.1; the port and the debugger come from the environment."""
    debug = debug_from_env(env)
    # With the debugger the reloader runs this twice; only the child process starts the loop.
    if not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        minute.start(_db_ok)
    app.run(
        host="127.0.0.1",
        port=int(env.get("GENDER_DASHBOARD_PORT", "5000")),
        debug=debug_from_env(env),
    )


if __name__ == "__main__":  # pragma: no cover - entry guard; run_dashboard is tested directly
    configure_logging()
    run_dashboard(os.environ)
