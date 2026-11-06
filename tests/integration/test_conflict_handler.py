"""Ошибки базы, которые схемы не успевают отсечь, доходят до клиента как 409."""


def test_unique_violation_names_the_constraint(client, api):
    api.label(name="bug")
    body = client.post("/v1/labels", json={"name": "bug"}).json()
    assert body["detail"].startswith("value already exists")
    assert body["detail"].endswith("labels_name_key")


def test_foreign_key_violation_names_the_constraint(client):
    body = client.post("/v1/tasks", json={"project_id": 1, "title": "T"}).json()
    assert body["detail"] == "related row is missing or still in use: tasks_project_id_fkey"


def test_restrict_violation_names_the_constraint(client, api):
    comment = api.comment()
    response = client.delete(f"/v1/users/{comment['author_id']}")
    assert response.status_code == 409
    # текст зависит от версии PostgreSQL: 16 — внешний ключ, 18 — restrict_violation
    detail = response.json()["detail"]
    assert detail.endswith(": comments_author_id_fkey")
    assert detail.startswith(
        (
            "related row is missing or still in use",
            "request violates a database constraint",
        )
    )


def test_not_null_violation_has_generic_message(client, api):
    project = api.project()
    body = client.patch(f"/v1/projects/{project['id']}", json={"name": None}).json()
    assert body == {"detail": "request violates a database constraint"}


def test_session_is_usable_after_a_conflict(client, api):
    api.label(name="bug")
    assert client.post("/v1/labels", json={"name": "bug"}).status_code == 409
    assert client.post("/v1/labels", json={"name": "other"}).status_code == 201
