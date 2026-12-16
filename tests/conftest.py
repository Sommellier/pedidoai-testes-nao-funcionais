from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("LLM_PROVIDER", "eco")

from app import database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db = tmp_path / "test.db"
    monkeypatch.setenv("PEDIDOAI_DB", str(db))
    monkeypatch.setenv("LLM_PROVIDER", "eco")
    database.state.set_database_available(True)
    with TestClient(app) as test_client:
        yield test_client
    database.state.set_database_available(True)

