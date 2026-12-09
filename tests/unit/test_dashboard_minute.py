"""The dashboard's minute loop: a live database check each minute, then one ping (0008.11c).

The dashboard does not call Telegram, so readiness is the database alone. The loop runs with or
without a ping key; the key only decides whether pings are sent.
"""

import time

import pytest

from gender_analyzer.infrastructure.observability import minute


class _Sends:
    def __init__(self) -> None:
        self.signals: list[str] = []

    def __call__(self, key: str | None, signal: str = "", slug: str = "") -> bool:
        self.signals.append(signal)
        return True


def test_database_down_pings_fail_and_recovery_pings_plain() -> None:
    sends = _Sends()
    states = [True, False, True]

    def db_check() -> bool:
        return states.pop(0)

    for _ in range(3):
        minute.tick("KEY", "dashboard", db_check=db_check, send=sends)

    assert sends.signals == ["", "/fail", ""]


def test_a_hung_database_check_times_out_and_pings_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(minute, "DB_TIMEOUT_S", 0.05)
    sends = _Sends()

    def hung() -> bool:
        time.sleep(0.5)  # blocking, like a stuck connection; the loop must not wait for it
        return True

    minute.tick("KEY", "dashboard", db_check=hung, send=sends)

    assert sends.signals == ["/fail"]


def test_without_a_key_nothing_is_sent() -> None:
    sends = _Sends()

    minute.tick(None, "dashboard", db_check=lambda: True, send=sends)

    assert sends.signals == []
