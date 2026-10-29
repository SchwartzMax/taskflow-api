import json
from types import SimpleNamespace

import pytest
from psycopg.errors import (
    CheckViolation,
    ForeignKeyViolation,
    NotNullViolation,
    UniqueViolation,
)
from sqlalchemy.exc import IntegrityError

from app.errors import integrity_error_handler


def with_constraint(error_class, name):
    """Ошибка psycopg с заданным именем ограничения в diag."""

    class Error(error_class):
        diag = SimpleNamespace(constraint_name=name)

    return Error()


def call(origin):
    response = integrity_error_handler(None, IntegrityError("insert", {}, origin))
    return response.status_code, json.loads(response.body)["detail"]


@pytest.mark.parametrize(
    "origin, detail",
    [
        (UniqueViolation(), "value already exists"),
        (ForeignKeyViolation(), "related row is missing or still in use"),
        (CheckViolation(), "request violates a database constraint"),
        (NotNullViolation(), "request violates a database constraint"),
    ],
)
def test_detail_depends_on_violation_kind(origin, detail):
    assert call(origin) == (409, detail)


def test_constraint_name_is_appended():
    status, detail = call(with_constraint(UniqueViolation, "users_email_key"))
    assert status == 409
    assert detail == "value already exists: users_email_key"


def test_constraint_name_for_foreign_key():
    _, detail = call(with_constraint(ForeignKeyViolation, "tasks_project_id_fkey"))
    assert detail == "related row is missing or still in use: tasks_project_id_fkey"


def test_exception_without_orig_is_still_a_conflict():
    response = integrity_error_handler(None, ValueError("boom"))
    assert response.status_code == 409
    assert json.loads(response.body) == {
        "detail": "request violates a database constraint"
    }
