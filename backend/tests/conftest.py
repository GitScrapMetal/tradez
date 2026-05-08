import os
import sqlite3
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """In-memory test DB: patches db.database.DB_PATH and runs init_db()."""
    path = str(tmp_path / "test.db")
    monkeypatch.setenv("TRADES_DB_PATH", path)
    import db.database as db_mod
    monkeypatch.setattr(db_mod, "DB_PATH", path)
    from db.database import init_db
    init_db()
    return path


@pytest.fixture
def mock_anthropic():
    """Mock anthropic.Anthropic so no real API calls are made."""
    with patch("anthropic.Anthropic") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client
        yield mock_client
