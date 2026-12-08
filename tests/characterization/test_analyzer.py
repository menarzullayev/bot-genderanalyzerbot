"""Characterisation of the analyzer's request, JSON parse and error handling (0008.17).

The model is replaced by a fake that replays a script. Each entry is a reply text, None
or an exception. Only the analyzer's own behaviour is checked here; the HTTP wire format
is tested in tests/test_gemini.py.
"""

import asyncio
import importlib
import json
from types import SimpleNamespace

import pytest
from gender_analyzer.infrastructure.database import db

CHAT = -100321
MODEL = "gemini-3.1-flash-lite-preview"


class FakeGemini:
    """Replays the script. Serves both the pre-refactor SDK call and the new generate_json."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self.models = SimpleNamespace(generate_content=self._sdk_generate)

    def _next(self, model, prompt):
        self.calls.append((model, prompt))
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    def _sdk_generate(self, *, model, contents, config):
        return SimpleNamespace(text=self._next(model, contents))

    async def generate_json(self, model, prompt):
        return self._next(model, prompt)


def _analyzer_with(fake):
    analysis = importlib.import_module("gender_analyzer.modules.analysis.application.analyzer")
    try:
        return analysis.Analyzer(fake)
    except TypeError:  # pre-refactor Analyzer takes no arguments and holds the client attribute
        instance = analysis.analyzer
        instance.client = fake
        return instance


@pytest.fixture(autouse=True)
def _clean_members():
    db.cursor.execute("DELETE FROM members")
    db.conn.commit()


@pytest.fixture
def sleeps(monkeypatch):
    waits = []

    async def fake_sleep(seconds, *args, **kwargs):
        waits.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    return waits


def _batch():
    db.add_or_update_member(1, CHAT, "Ali", "Valiyev", "ali_v")
    db.add_or_update_member(2, CHAT, "Madina", "Karimova", "madina_k")
    return [m for m in db.get_unanalyzed_members(CHAT) if m[0] in (1, 2)]


def _run(fake, batch, retries=5):
    asyncio.run(_analyzer_with(fake)._process_batch(CHAT, batch, retries=retries))


def _gender(uid):
    db.cursor.execute("SELECT gender FROM members WHERE user_id = ? AND chat_id = ?", (uid, CHAT))
    return db.cursor.fetchone()[0]


def test_success_stores_each_answer_and_sends_the_expected_prompt():
    fake = FakeGemini(['{"1": "Male", "2": "Female"}'])
    _run(fake, _batch())

    assert len(fake.calls) == 1
    model, prompt = fake.calls[0]
    assert model == MODEL
    assert "Input Data" in prompt
    assert json.dumps({"uid": 1, "first": "Ali", "last": "Valiyev", "user": "ali_v"}) in prompt
    assert _gender(1) == "Male"
    assert _gender(2) == "Female"


def test_503_waits_10_then_20_seconds_and_then_succeeds(sleeps):
    fake = FakeGemini(
        [Exception("503 UNAVAILABLE"), Exception("503 UNAVAILABLE"), '{"1": "Male", "2": "Female"}']
    )
    _run(fake, _batch())

    assert len(fake.calls) == 3
    assert sleeps == [10, 20]
    assert _gender(1) == "Male"
    assert _gender(2) == "Female"


def test_503_on_every_attempt_gives_up_after_five_tries(sleeps, capsys):
    fake = FakeGemini([Exception("503 UNAVAILABLE")] * 5)
    _run(fake, _batch())

    assert len(fake.calls) == 5
    assert sleeps == [10, 20, 30, 40]
    assert _gender(1) == "Unknown"
    assert _gender(2) == "Unknown"
    assert "AI tahlilida xatolik" in capsys.readouterr().out


def test_other_error_is_reported_without_retry(sleeps, capsys):
    fake = FakeGemini([Exception("400 INVALID_ARGUMENT")])
    _run(fake, _batch())

    assert len(fake.calls) == 1
    assert sleeps == []
    assert _gender(1) == "Unknown"
    assert "AI tahlilida xatolik: 400 INVALID_ARGUMENT" in capsys.readouterr().out


def test_non_json_answer_is_reported_and_nothing_is_stored(sleeps, capsys):
    fake = FakeGemini(["Male or Female"])
    _run(fake, _batch())

    assert len(fake.calls) == 1
    assert sleeps == []
    assert _gender(1) == "Unknown"
    assert "AI tahlilida xatolik" in capsys.readouterr().out


def test_empty_answer_is_reported_and_nothing_is_stored(sleeps, capsys):
    fake = FakeGemini([None])
    _run(fake, _batch())

    assert len(fake.calls) == 1
    assert sleeps == []
    assert _gender(1) == "Unknown"
    assert "AI tahlilida xatolik" in capsys.readouterr().out
