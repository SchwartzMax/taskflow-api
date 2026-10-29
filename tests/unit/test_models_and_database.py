from app import database
from app.models import Base, Comment, Label, Project, Task, User


def test_metadata_has_five_tables():
    assert set(Base.metadata.tables) == {
        "users",
        "projects",
        "labels",
        "tasks",
        "comments",
    }


def constraint_names(model):
    return {c.name for c in model.__table__.constraints if c.name}


def test_check_constraints_are_named():
    assert "ck_users_role" in constraint_names(User)
    assert "ck_labels_color" in constraint_names(Label)
    assert {"ck_tasks_status", "ck_tasks_priority"} <= constraint_names(Task)
    assert "ck_comments_body" in constraint_names(Comment)


def test_foreign_key_actions():
    def action(model, column):
        (fk,) = model.__table__.c[column].foreign_keys
        return fk.ondelete

    assert action(Task, "project_id") == "CASCADE"
    assert action(Task, "assignee_id") == "SET NULL"
    assert action(Task, "label_id") == "SET NULL"
    assert action(Comment, "task_id") == "CASCADE"
    assert action(Comment, "author_id") == "RESTRICT"


def test_unique_columns():
    assert User.__table__.c.email.unique
    assert Label.__table__.c.name.unique
    assert not Project.__table__.c.name.unique


def test_get_session_yields_session_and_closes_it(monkeypatch):
    events = []

    class FakeSession:
        def __enter__(self):
            events.append("open")
            return self

        def __exit__(self, *exc):
            events.append("close")

    monkeypatch.setattr(database, "SessionLocal", FakeSession)

    gen = database.get_session()
    session = next(gen)
    assert isinstance(session, FakeSession)
    assert events == ["open"]

    gen.close()
    assert events == ["open", "close"]


def test_engine_checks_connections_before_use():
    assert database.engine.pool._pre_ping is True
