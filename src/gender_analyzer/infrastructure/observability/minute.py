"""The dashboard's minute loop: a live database check each minute, then one Healthchecks.io ping.

Decision 0008.11c. The dashboard does not call Telegram, so readiness is the database alone and
uses the same answer as /ready. The loop runs with or without a ping key; the key only decides
whether pings are sent. The check runs on a thread with a timeout, so a stuck connection cannot
stop the loop.
"""

import logging
import os
import threading
import time
from collections.abc import Callable

from gender_analyzer.infrastructure.observability.heartbeat import ping

DB_TIMEOUT_S = 2.0
INTERVAL_S = 60.0
SLUG = "bot-genderanalyzerbot-dashboard"

log = logging.getLogger(__name__)


def _db_ok(db_check: Callable[[], bool]) -> bool:
    result: list[bool] = []

    def run() -> None:
        try:
            result.append(bool(db_check()))
        except Exception:
            result.append(False)

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    worker.join(DB_TIMEOUT_S)
    return bool(result and result[0])


def tick(
    key: str | None,
    slug: str,
    *,
    db_check: Callable[[], bool],
    send: Callable[..., bool] = ping,
) -> None:
    """One minute: the database check, then one ping (plain when ready, `/fail` when not)."""
    ready = _db_ok(db_check)
    if key:
        send(key, "" if ready else "/fail", slug)


def start(db_check: Callable[[], bool], *, interval: float = INTERVAL_S) -> threading.Thread:
    """Run the loop on a daemon thread: `/start` once if a key is set, then a tick per interval."""
    key = os.environ.get("HC_PING_KEY") or None

    def loop() -> None:
        if key:
            ping(key, "/start", SLUG)
        while True:
            tick(key, SLUG, db_check=db_check)
            time.sleep(interval)

    thread = threading.Thread(target=loop, name="minute-heartbeat", daemon=True)
    thread.start()
    return thread
