"""Pytest setup: every test works on temporary files, never on real data."""

import pytest

import app_manager
import database
import lock_manager
import settings_manager


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):

    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")
    monkeypatch.setattr(database, "_ready_path", None)
    monkeypatch.setattr(app_manager, "APPS_FILE", tmp_path / "apps.json")
    monkeypatch.setattr(lock_manager, "LOCKS_FILE", tmp_path / "locks.json")
    monkeypatch.setattr(
        settings_manager, "SETTINGS_FILE", tmp_path / "settings.json"
    )

    return tmp_path


@pytest.fixture
def fake_exe(tmp_path):
    """A real (empty) file called Example.exe."""

    path = tmp_path / "Example.exe"
    path.write_bytes(b"")

    return path
