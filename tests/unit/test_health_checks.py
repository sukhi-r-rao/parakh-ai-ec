"""The health checks must report failure instead of raising."""

from unittest.mock import MagicMock

import pytest

from app.services import health, storage


def test_health_database_check_returns_false_when_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = MagicMock()
    engine.connect.side_effect = OSError("refused")
    monkeypatch.setattr(health, "get_engine", lambda: engine)
    assert health.check_database() is False


def test_health_database_check_returns_true_when_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(health, "get_engine", lambda: MagicMock())
    assert health.check_database() is True


def test_health_redis_check_returns_false_when_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(health.Redis, "from_url", MagicMock(side_effect=OSError("refused")))
    assert health.check_redis() is False


def test_health_worker_check_returns_queue_names(monkeypatch: pytest.MonkeyPatch) -> None:
    inspector = MagicMock()
    inspector.ping.return_value = {"fast@abc": {"ok": "pong"}, "heavy@def": {"ok": "pong"}}
    monkeypatch.setattr(health.celery_app.control, "inspect", lambda **_: inspector)
    assert health.check_workers() == {"fast", "heavy"}


def test_health_worker_check_returns_empty_when_nothing_replies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inspector = MagicMock()
    inspector.ping.return_value = None
    monkeypatch.setattr(health.celery_app.control, "inspect", lambda **_: inspector)
    assert health.check_workers() == set()


@pytest.mark.parametrize(("exists", "creates"), [(True, 0), (False, 1)])
def test_storage_bucket_is_created_only_when_missing(exists: bool, creates: int) -> None:
    client = MagicMock()
    client.bucket_exists.return_value = exists
    storage.ensure_bucket(client, "uploads")
    assert client.make_bucket.call_count == creates
