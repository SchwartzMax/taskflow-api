from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.models import Project, User
from app.routers.common import apply_changes, get_or_404
from app.schemas import ProjectUpdate


def test_get_or_404_returns_found_object():
    project = Project(id=7, name="P")
    session = MagicMock()
    session.get.return_value = project

    assert get_or_404(session, Project, 7) is project
    session.get.assert_called_once_with(Project, 7)


def test_get_or_404_names_model_and_id():
    session = MagicMock()
    session.get.return_value = None

    with pytest.raises(HTTPException) as error:
        get_or_404(session, User, 42)

    assert error.value.status_code == 404
    assert error.value.detail == "user 42 not found"


def test_apply_changes_sets_only_passed_fields():
    obj = SimpleNamespace(name="old", description="keep")
    apply_changes(obj, ProjectUpdate(name="new"))
    assert (obj.name, obj.description) == ("new", "keep")


def test_apply_changes_can_set_null_explicitly():
    obj = SimpleNamespace(name="old", description="text")
    apply_changes(obj, ProjectUpdate(description=None))
    assert (obj.name, obj.description) == ("old", None)


def test_apply_changes_with_empty_payload_changes_nothing():
    obj = SimpleNamespace(name="old", description="text")
    apply_changes(obj, ProjectUpdate())
    assert (obj.name, obj.description) == ("old", "text")
