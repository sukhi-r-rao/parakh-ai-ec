from scripts.export_openapi import TARGET, schema_text


def test_openapi_file_for_frontend_types_is_current() -> None:
    # If this fails: python scripts/export_openapi.py && npm --prefix frontend run gen:api
    assert TARGET.read_text(encoding="utf-8") == schema_text()
