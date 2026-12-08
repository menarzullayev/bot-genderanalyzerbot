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
