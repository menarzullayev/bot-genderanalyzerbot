"""Characterisation of the text report and the diagram file path (0008.17)."""

import os

import pytest
from gender_analyzer.infrastructure import database as database_module
from gender_analyzer.infrastructure.database import Database
from gender_analyzer.modules.reporting.application import reporter as reporter_module

CHAT = -100123


@pytest.fixture
def report_env(tmp_path, monkeypatch):
    monkeypatch.setattr(database_module, "DB_PATH", str(tmp_path / "members.db"))
    store = Database()
    monkeypatch.setattr(reporter_module.db, "get_stats", store.get_stats)
    monkeypatch.chdir(tmp_path)
    yield store
    store.close()


def test_report_text_and_diagram_file(report_env):
    store = report_env
    store.add_or_update_member(1, CHAT, "Ali", None, None)
    store.add_or_update_member(2, CHAT, "Gul", None, None)
    store.update_gender(1, CHAT, "Male")
    store.update_gender(2, CHAT, "Female")

    text, path = reporter_module.Reporter().generate_report(CHAT, "Test")

    assert path == os.path.join("outputs", f"report_{CHAT}.png")
    assert os.path.exists(path)
    assert text.startswith("📊 **Test uchun Gender Analizi:**\n\n")
    assert "- Erkaklar: 1 ta (50.0%)" in text
    assert "- Ayollar: 1 ta (50.0%)" in text
    assert text.endswith("\nTotal: 2")


def test_empty_chat_has_no_report(report_env):
    text, path = reporter_module.Reporter().generate_report(CHAT, "Empty")

    assert text == "Ma'lumotlar topilmadi."
    assert path is None
