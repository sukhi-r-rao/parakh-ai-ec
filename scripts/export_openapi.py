"""Write the API schema that the frontend types are generated from.

Run from the repository root, then ``npm --prefix frontend run gen:api``.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

TARGET = ROOT / "frontend" / "openapi.json"


def schema_text() -> str:
    schema = create_app(Settings(environment="development")).openapi()
    return json.dumps(schema, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    TARGET.write_text(schema_text(), encoding="utf-8", newline="\n")
