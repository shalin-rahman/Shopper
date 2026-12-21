"""Ensure docs/openapi.json stays in sync with FastAPI routes and schemas."""

from __future__ import annotations

import json
import os

import fastapi
import pydantic

from scripts.export_openapi import OUT_PATH, generate_schema


def test_openapi_json_is_current():
    assert OUT_PATH.exists(), "docs/openapi.json is missing; run python scripts/export_openapi.py"
    expected = json.loads(generate_schema())
    actual = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    assert actual == expected, (
        "docs/openapi.json is stale; run python scripts/export_openapi.py. If no route or schema changed, "
        f"a FastAPI/pydantic upgrade changed the output (now fastapi {fastapi.__version__}, "
        f"pydantic {pydantic.VERSION}); regenerate and commit the file."
    )


def test_generate_schema_restores_testing_env(monkeypatch):
    monkeypatch.setenv("TESTING", "custom")
    generate_schema()
    assert os.environ["TESTING"] == "custom"
    monkeypatch.delenv("TESTING")
    generate_schema()
    assert "TESTING" not in os.environ
