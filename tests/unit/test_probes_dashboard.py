"""Dashboard probes: /health, /ready (database only), /metrics with low-cardinality labels."""

import json
from types import SimpleNamespace

import pytest
from gender_analyzer.infrastructure import database as database_module
from gender_analyzer.infrastructure.database import Database
from gender_analyzer.presentation.dashboard import app as dashboard


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database_module, "DB_PATH", str(tmp_path / "members.db"))
    store = Database()
    monkeypatch.setattr(dashboard, "db", store)
    dashboard.app.testing = True
    yield dashboard.app.test_client()
    store.close()


def test_health_is_live(client) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_ready_is_200_with_a_working_database(client) -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert json.loads(response.data) == {"status": "ready", "db": True}


def test_ready_is_503_when_the_database_fails(client, monkeypatch) -> None:
    class Broken:
        def execute(self, *args, **kwargs):
            raise RuntimeError("db down")

    monkeypatch.setattr(dashboard, "db", SimpleNamespace(conn=Broken()))

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.get_json() == {"status": "not_ready", "db": False}


def test_metrics_count_requests_by_route_without_ids(client) -> None:
    client.get("/health")
    client.get("/api/stats/-100123")

    body = client.get("/metrics").get_data(as_text=True)

    assert "gender_dashboard_requests_total" in body
    assert 'route="' in body
    assert "-100123" not in body
    assert "chat_id" not in body
