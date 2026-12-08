"""The Werkzeug debugger (code execution in the browser) is off unless GENDER_DASHBOARD_DEBUG
enables it."""

import pytest
from gender_analyzer.presentation.dashboard.app import debug_from_env

OFF_VALUES = [
    {},
    {"GENDER_DASHBOARD_DEBUG": ""},
    {"GENDER_DASHBOARD_DEBUG": "0"},
    {"GENDER_DASHBOARD_DEBUG": "no"},
]


@pytest.mark.parametrize("env", OFF_VALUES)
def test_debug_is_off_by_default(env: dict[str, str]) -> None:
    assert debug_from_env(env) is False


@pytest.mark.parametrize("value", ["1", "true", "YES", " on "])
def test_debug_is_on_only_when_explicitly_enabled(value: str) -> None:
    assert debug_from_env({"GENDER_DASHBOARD_DEBUG": value}) is True


def test_run_dashboard_passes_debug_and_port(monkeypatch: pytest.MonkeyPatch) -> None:
    from gender_analyzer.presentation.dashboard import app as dashboard

    seen: dict[str, object] = {}
    monkeypatch.setattr(dashboard.app, "run", lambda **kwargs: seen.update(kwargs))

    dashboard.run_dashboard({"GENDER_DASHBOARD_PORT": "5123"})

    assert seen == {"host": "127.0.0.1", "port": 5123, "debug": False}


def test_run_dashboard_enables_debug_only_when_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    from gender_analyzer.presentation.dashboard import app as dashboard

    seen: dict[str, object] = {}
    monkeypatch.setattr(dashboard.app, "run", lambda **kwargs: seen.update(kwargs))

    dashboard.run_dashboard({"GENDER_DASHBOARD_DEBUG": "1"})

    assert seen == {"host": "127.0.0.1", "port": 5000, "debug": True}
