from app.db.models import Base, new_id


def test_database_ids_are_prefixed_and_unique() -> None:
    first, second = new_id("an"), new_id("an")
    assert first.startswith("an_")
    assert len(first) == len("an_") + 26
    assert first != second


def test_database_has_every_table_in_the_specification() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "analyses",
        "jobs",
        "files",
        "feedback",
        "models",
        "audit_log",
    }
