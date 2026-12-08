"""Characterisation of the member database and the dashboard JSON API (0008.17).

Expected values were produced by the code before the L3 move and are pinned here.
Every test uses its own temporary SQLite file.
"""

import pytest
from gender_analyzer.infrastructure import database as database_module
from gender_analyzer.infrastructure.database import Database

CHAT = -100123


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(database_module, "DB_PATH", str(tmp_path / "members.db"))
    store = Database()
    store.delete_all_members()  # DATABASE_URL (db-matrix) may point at a shared, non-empty database
    yield store
    store.close()


def _seed(db):
    db.add_or_update_member(1, CHAT, "Ali", "Valiyev", "ali_v")
    db.add_or_update_member(2, CHAT, "Gulnora", "Karimova", "gulnora")
    db.add_or_update_member(3, CHAT, "Bobur", None, None)
    db.add_or_update_member(4, CHAT, "Deleted", None, None, is_deleted=1)
    db.update_gender(1, CHAT, "Male")
    db.update_gender(2, CHAT, "Female")


def test_unanalyzed_members_are_the_unknown_non_deleted_ones(db):
    _seed(db)

    assert db.get_unanalyzed_members(CHAT) == [(3, "Bobur", None, None)]


def test_stats_count_genders_and_deleted_separately(db):
    _seed(db)

    assert db.get_stats(CHAT) == {"Male": 1, "Female": 1, "Unknown": 1, "Deleted": 1}


def test_stats_of_an_empty_chat_are_empty(db):
    assert db.get_stats(CHAT) == {}


def test_paginated_filter_by_gender_and_total(db):
    _seed(db)

    rows = db.get_members_paginated(CHAT, gender="Male")

    assert [r["user_id"] for r in rows] == [1]
    assert db.get_total_count(CHAT, gender="Male") == 1
    assert db.get_total_count(CHAT, gender="Deleted") == 1
    assert db.get_total_count(CHAT) == 4


def test_search_matches_name_and_username(db):
    _seed(db)

    assert db.get_total_count(CHAT, search="gulnora") == 1
    assert db.get_total_count(CHAT, search="Karim") == 1
    assert db.get_total_count(CHAT, search="nomatch") == 0


def test_all_chats_lists_each_chat_once(db):
    _seed(db)
    db.add_or_update_member(9, -100999, "X", None, None)

    assert sorted(c["id"] for c in db.get_all_chats()) == [-100999, CHAT]
    assert db.get_all_chats()[0]["name"].startswith("Chat ")


@pytest.fixture
def client(db, monkeypatch):
    from gender_analyzer.presentation.dashboard import app as dashboard

    monkeypatch.setattr(dashboard, "db", db)
    dashboard.app.testing = True
    return dashboard.app.test_client()


def test_api_stats_returns_the_counts(db, client):
    _seed(db)

    response = client.get(f"/api/stats/{CHAT}")

    assert response.status_code == 200
    assert response.get_json() == {"Male": 1, "Female": 1, "Unknown": 1, "Deleted": 1}


def test_api_members_pages_the_results(db, client):
    _seed(db)

    body = client.get(f"/api/members/{CHAT}?limit=2&page=1").get_json()

    assert body["total"] == 4
    assert body["pages"] == 2
    assert body["page"] == 1
    assert len(body["members"]) == 2


def test_api_members_filters_by_search(db, client):
    _seed(db)

    body = client.get(f"/api/members/{CHAT}?search=ali").get_json()

    assert body["total"] == 1
    assert body["members"][0]["user_id"] == 1
