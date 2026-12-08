"""The analysis entry point keeps its error handling: Ctrl-C and errors are printed, exit 0."""

import pytest
from gender_analyzer.runtime import main as runtime_main


def test_success_returns_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    async def ok() -> None:
        return None

    monkeypatch.setattr(runtime_main, "main", ok)

    assert runtime_main._cli([]) == 0


def test_keyboard_interrupt_is_reported(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    async def interrupted() -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(runtime_main, "main", interrupted)

    assert runtime_main._cli([]) == 0
    assert "To'xtatildi." in capsys.readouterr().out


def test_error_is_reported(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    async def broken() -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(runtime_main, "main", broken)

    assert runtime_main._cli([]) == 0
    assert "Kutilmagan xatolik: boom" in capsys.readouterr().out
