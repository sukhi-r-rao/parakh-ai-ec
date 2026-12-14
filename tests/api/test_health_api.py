import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services import health


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(Settings()), raise_server_exceptions=False)


def _fake(monkeypatch: pytest.MonkeyPatch, database: bool, redis: bool, workers: set[str]) -> None:
    monkeypatch.setattr(health, "check_database", lambda: database)
    monkeypatch.setattr(health, "check_redis", lambda: redis)
    monkeypatch.setattr(health, "check_workers", lambda: workers)


def test_health_all_services_up(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    _fake(monkeypatch, True, True, {"fast", "heavy"})
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_heavy_worker_down_is_degraded(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake(monkeypatch, True, True, {"fast"})
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["components"]["worker_heavy"] == "down"


@pytest.mark.parametrize(("database", "redis"), [(False, True), (True, False)])
def test_health_required_service_down_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, database: bool, redis: bool
) -> None:
    _fake(monkeypatch, database, redis, set())
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_errors_unknown_path_uses_error_format(client: TestClient) -> None:
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_errors_unexpected_failure_hides_internal_message(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode() -> bool:
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(health, "check_database", explode)
    response = client.get("/api/v1/health")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text


@pytest.mark.parametrize(("environment", "status"), [("development", 200), ("production", 404)])
def test_security_api_docs_disabled_in_production(environment: str, status: int) -> None:
    client = TestClient(create_app(Settings(environment=environment)))  # type: ignore[arg-type]
    assert client.get("/api/docs").status_code == status
    assert client.get("/api/openapi.json").status_code == status
