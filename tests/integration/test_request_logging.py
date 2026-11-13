import logging

import pytest
from sqlalchemy.exc import OperationalError

from app.database import get_session
from app.main import app


@pytest.fixture
def records(caplog):
    # логгер приложения не передаёт записи корневому, поэтому подключаем перехватчик напрямую
    logger = logging.getLogger("taskflow")
    old_level = logger.level
    logger.setLevel(logging.DEBUG)
    logger.addHandler(caplog.handler)
    yield caplog
    logger.removeHandler(caplog.handler)
    logger.setLevel(old_level)


def levels(records, name):
    return [r.levelname for r in records.records if r.name == name]


def test_successful_request_logged_as_info_and_debug(client, records):
    client.get("/health")
    http = [r for r in records.records if r.name == "taskflow.http"]
    assert [r.levelname for r in http] == ["DEBUG", "INFO"]
    assert "GET /health -> 200" in http[1].getMessage()


def test_client_error_logged_as_warning(client, records):
    assert client.get("/v1/tasks/999").status_code == 404
    assert "WARNING" in levels(records, "taskflow.http")


def test_conflict_logged_as_warning(client, api, records):
    api.user()
    assert (
        client.post(
            "/v1/users", json={"email": "ivan@example.com", "display_name": "Другой"}
        ).status_code
        == 409
    )
    assert "WARNING" in levels(records, "taskflow.http")


def test_patch_logs_changed_fields_at_debug(client, api, records):
    project = api.project()
    client.patch(f"/v1/projects/{project['id']}", json={"name": "Новое"})
    debug = [r.getMessage() for r in records.records if r.name == "taskflow.db"]
    assert debug == ["Project: меняем поля ['name']"]


def broken_session():
    raise RuntimeError("что-то пошло не так")
    yield


def test_unhandled_error_is_logged_and_returns_500(client, records):
    app.dependency_overrides[get_session] = broken_session
    try:
        response = client.get("/v1/tasks")
    finally:
        app.dependency_overrides.pop(get_session)
    assert response.status_code == 500
    assert response.json() == {"detail": "internal server error"}
    errors = [r for r in records.records if r.levelname == "ERROR"]
    assert errors and errors[0].exc_info


class DeadSession:
    def execute(self, *args, **kwargs):
        raise OperationalError("select 1", {}, Exception("connection refused"))


def dead_session():
    yield DeadSession()


def test_health_reports_unavailable_database_as_critical(client, records):
    app.dependency_overrides[get_session] = dead_session
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.pop(get_session)
    assert response.status_code == 503
    assert "CRITICAL" in levels(records, "taskflow.health")
