"""Export the FastAPI OpenAPI schema to docs/openapi.json."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
API_DIR = ROOT / "apps" / "api"
OUT_PATH = ROOT / "docs" / "openapi.json"


def generate_schema() -> str:
    # TESTING lets main import without a real JWT secret; put the old value back so callers see no change.
    previous = os.environ.get("TESTING")
    os.environ["TESTING"] = "1"
    try:
        if str(API_DIR) not in sys.path:
            sys.path.insert(0, str(API_DIR))
        from main import app

        return json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"
    finally:
        if previous is None:
            os.environ.pop("TESTING", None)
        else:
            os.environ["TESTING"] = previous


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(generate_schema(), encoding="utf-8")


if __name__ == "__main__":
    main()
