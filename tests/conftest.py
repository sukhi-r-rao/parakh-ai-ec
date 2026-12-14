"""Shared fixtures.

Environment variables are set before the application is imported, because the
rate limiter and database engine read them once.
"""

import os

os.environ["RATELIMIT_STORAGE_URI"] = "memory://"
os.environ["MOCK_STAGE_DELAY_SECONDS"] = "0"
os.environ["SYNC_WAIT_SECONDS"] = "1"
if os.environ.get("TEST_DATABASE_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]

from collections.abc import Iterator  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db.session import get_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.ratelimit import limiter  # noqa: E402
from app.services import pipeline, queue  # noqa: E402
from app.services.storage import get_storage  # noqa: E402

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "backend" / "alembic.ini"
TABLES = "users, analyses, jobs, files, feedback, models, audit_log"


class MemoryStorage:
    """Object storage held in a dictionary."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def put_file(self, key: str, path: Path, mime: str) -> None:
        self.objects[key] = path.read_bytes()

    def put_bytes(self, key: str, data: bytes, mime: str) -> None:
        self.objects[key] = data

    def stream(self, key: str) -> Iterator[bytes]:
        yield self.objects[key]

    def delete(self, key: str) -> None:
        self.objects.pop(key, None)


@pytest.fixture
def storage() -> MemoryStorage:
    return MemoryStorage()


@pytest.fixture
def database() -> None:
    """An empty, migrated database. Skips when none is configured."""
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("TEST_DATABASE_URL is not set")
    command.upgrade(Config(str(ALEMBIC_INI)), "head")
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE {TABLES} CASCADE"))


@pytest.fixture
def client(
    database: None, storage: MemoryStorage, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """The API with in-memory storage, running queued jobs immediately."""

    def run_now(_queue: str, analysis_id: str) -> None:
        with Session(get_engine()) as session:
            pipeline.run(session, storage, analysis_id)

    monkeypatch.setattr(queue, "require_worker", lambda _queue: None)
    monkeypatch.setattr(queue, "dispatch", run_now)
    limiter.reset()
    app = create_app()
    app.dependency_overrides[get_storage] = lambda: storage
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
