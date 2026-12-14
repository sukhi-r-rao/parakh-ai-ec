"""Migration tests against a real PostgreSQL.

Skipped unless TEST_DATABASE_URL points to a disposable database, because the
test drops every table.
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Analysis, Job

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
ALEMBIC_INI = Path(__file__).resolve().parents[2] / "backend" / "alembic.ini"

pytestmark = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is not set")


@pytest.fixture
def alembic_config(monkeypatch: pytest.MonkeyPatch) -> Iterator[Config]:
    assert TEST_DATABASE_URL
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
    get_settings.cache_clear()
    config = Config(str(ALEMBIC_INI))
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield config
    command.downgrade(config, "base")
    get_settings.cache_clear()


def test_database_migrations_match_models(alembic_config: Config) -> None:
    # Raises if the models have changes that no migration covers.
    command.check(alembic_config)


def test_database_deleting_analysis_removes_its_jobs(alembic_config: Config) -> None:
    assert TEST_DATABASE_URL
    engine = create_engine(TEST_DATABASE_URL)
    with Session(engine) as session:
        analysis = Analysis(modality="audio", status="queued")
        session.add(analysis)
        session.flush()
        session.add(Job(analysis_id=analysis.id))
        session.commit()

        session.delete(analysis)
        session.commit()
        assert session.scalars(select(Job)).all() == []
    engine.dispose()


def test_database_rejects_unknown_source(alembic_config: Config) -> None:
    assert TEST_DATABASE_URL
    engine = create_engine(TEST_DATABASE_URL)
    with Session(engine) as session:
        session.add(Analysis(modality="audio", status="queued", source="fax"))
        with pytest.raises(IntegrityError):
            session.commit()
    engine.dispose()
