import pytest
from fastapi.testclient import TestClient

from app import api
from app.chores import ChoreList, Status


@pytest.fixture
def client(monkeypatch):
    """A test client with a fresh, empty chore list for every test."""
    monkeypatch.setattr(api, "chore_list", ChoreList())
    return TestClient(api.app)


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_is_empty_at_the_start(client):
    response = client.get("/chores")
    assert response.status_code == 200
    assert response.json() == []


def test_add_creates_chore_with_defaults(client):
    response = client.post("/chores", json={"name": "Water trees"})
    assert response.status_code == 201
    assert response.json() == {
        "name": "Water trees",
        "status": "Not started",
        "assignee": "Unassigned",
        "repeat": "None",
        "completed_on": None,
    }


def test_add_with_assignee_and_repeat(client):
    response = client.post(
        "/chores",
        json={"name": "Clean toilets", "assignee": "Ryan", "repeat": "Weekly"},
    )
    assert response.status_code == 201
    assert response.json()["assignee"] == "Ryan"
    assert response.json()["repeat"] == "Weekly"


def test_added_chore_appears_in_the_list(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.get("/chores")
    assert [chore["name"] for chore in response.json()] == ["Water trees"]


def test_list_is_sorted_by_name(client):
    for name in ["Wash dishes", "Clean dog bowl", "Vacuum bedroom"]:
        client.post("/chores", json={"name": name})
    names = [chore["name"] for chore in client.get("/chores").json()]
    assert names == ["Clean dog bowl", "Vacuum bedroom", "Wash dishes"]


def test_list_is_sorted_by_name_across_statuses(client):
    for name in ["Wash dishes", "Clean dog bowl", "Vacuum bedroom"]:
        client.post("/chores", json={"name": name})
    # There is no status endpoint yet, so change one chore directly.
    api.chore_list.set_status("Clean dog bowl", Status.DONE)
    api.chore_list.set_status("Wash dishes", Status.IN_PROGRESS)
    names = [chore["name"] for chore in client.get("/chores").json()]
    assert names == ["Clean dog bowl", "Vacuum bedroom", "Wash dishes"]


def test_assignee_none_text_becomes_unassigned(client):
    response = client.post("/chores", json={"name": "Water trees", "assignee": "none"})
    assert response.json()["assignee"] == "Unassigned"


def test_duplicate_name_is_rejected(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.post("/chores", json={"name": "Water trees"})
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_empty_name_is_rejected(client):
    response = client.post("/chores", json={"name": ""})
    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"]


def test_assignee_over_64_characters_is_rejected(client):
    response = client.post("/chores", json={"name": "Water trees", "assignee": "x" * 65})
    assert response.status_code == 400
    assert "64" in response.json()["detail"]


def test_assignee_at_64_characters_is_accepted(client):
    response = client.post("/chores", json={"name": "Water trees", "assignee": "x" * 64})
    assert response.status_code == 201


def test_unknown_repeat_value_is_rejected(client):
    response = client.post("/chores", json={"name": "Water trees", "repeat": "Yearly"})
    assert response.status_code == 422


def test_missing_name_is_rejected(client):
    response = client.post("/chores", json={})
    assert response.status_code == 422