import importlib

import pytest

import app.config


@pytest.fixture
def reload_config(monkeypatch):
    yield lambda: importlib.reload(app.config)
    monkeypatch.undo()
    importlib.reload(app.config)


def test_database_url_defaults_to_local_postgres(monkeypatch, reload_config):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    config = reload_config()
    assert config.DATABASE_URL == (
        "postgresql+psycopg://taskflow:taskflow@localhost:5432/taskflow"
    )


def test_database_url_comes_from_environment(monkeypatch, reload_config):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/other")
    config = reload_config()
    assert config.DATABASE_URL == "postgresql+psycopg://u:p@db:5432/other"


def test_api_metadata():
    assert app.config.API_TITLE == "TaskFlow API"
    assert app.config.API_VERSION == "1.0.0"
