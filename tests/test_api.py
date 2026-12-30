from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import api
from app.chores import ChoreList, Status
from app.storage import ChoreStore


@pytest.fixture
def client(monkeypatch, tmp_path):
    """A test client with an empty chore list and its own temporary database."""
    monkeypatch.setattr(api, "chore_list", ChoreList())
    monkeypatch.setattr(api, "store", ChoreStore(tmp_path / "chores.db"))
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


# ---- get one chore ----


def test_get_one_chore(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.get("/chores/Water trees")
    assert response.status_code == 200
    assert response.json()["name"] == "Water trees"


def test_get_missing_chore_returns_404_with_message(client):
    response = client.get("/chores/Water trees")
    assert response.status_code == 404
    assert "does not exist" in response.json()["detail"]


# ---- change status ----


def test_set_status_to_in_progress(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.put("/chores/Water trees/status", json={"status": "In progress"})
    assert response.status_code == 200
    assert response.json()["status"] == "In progress"
    assert client.get("/chores/Water trees").json()["status"] == "In progress"


def test_set_status_done_records_the_date(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.put(
        "/chores/Water trees/status?today=2026-12-21", json={"status": "Done"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "Done"
    assert response.json()["completed_on"] == "2026-12-21"


def test_moving_a_done_chore_back_clears_the_date(client):
    client.post("/chores", json={"name": "Water trees"})
    client.put("/chores/Water trees/status?today=2026-12-21", json={"status": "Done"})
    response = client.put("/chores/Water trees/status", json={"status": "Not started"})
    assert response.json()["completed_on"] is None


def test_set_status_on_missing_chore_returns_404(client):
    response = client.put("/chores/Water trees/status", json={"status": "Done"})
    assert response.status_code == 404
    assert "does not exist" in response.json()["detail"]


def test_set_status_with_unknown_value_is_rejected(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.put("/chores/Water trees/status", json={"status": "done-ish"})
    assert response.status_code == 422


def test_set_status_with_bad_date_is_rejected(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.put(
        "/chores/Water trees/status?today=not-a-date", json={"status": "Done"}
    )
    assert response.status_code == 422


# ---- change assignee ----


def test_assign_a_chore(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.put("/chores/Water trees/assignee", json={"assignee": "Ryan"})
    assert response.status_code == 200
    assert response.json()["assignee"] == "Ryan"
    assert client.get("/chores/Water trees").json()["assignee"] == "Ryan"


def test_assign_none_text_goes_back_to_unassigned(client):
    client.post("/chores", json={"name": "Water trees", "assignee": "Ryan"})
    response = client.put("/chores/Water trees/assignee", json={"assignee": "none"})
    assert response.json()["assignee"] == "Unassigned"


def test_assign_null_goes_back_to_unassigned(client):
    client.post("/chores", json={"name": "Water trees", "assignee": "Ryan"})
    response = client.put("/chores/Water trees/assignee", json={"assignee": None})
    assert response.json()["assignee"] == "Unassigned"


def test_assign_missing_chore_returns_404(client):
    response = client.put("/chores/Water trees/assignee", json={"assignee": "Ryan"})
    assert response.status_code == 404


def test_assign_over_64_characters_is_rejected(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.put("/chores/Water trees/assignee", json={"assignee": "x" * 65})
    assert response.status_code == 400
    assert "64" in response.json()["detail"]


def test_assign_at_64_characters_is_accepted(client):
    client.post("/chores", json={"name": "Water trees"})
    response = client.put("/chores/Water trees/assignee", json={"assignee": "x" * 64})
    assert response.status_code == 200


# ---- reset ----

MONDAY = "2026-12-21"
TUESDAY = "2026-12-22"
NEXT_MONDAY = "2026-12-28"


def _finish(client, name, repeat, day):
    client.post("/chores", json={"name": name, "repeat": repeat})
    client.put(f"/chores/{name}/status?today={day}", json={"status": "Done"})


def test_reset_returns_chores_whose_week_has_ended(client):
    _finish(client, "Clean toilets", "Weekly", MONDAY)
    response = client.post(f"/chores/reset?today={NEXT_MONDAY}")
    assert response.status_code == 200
    assert [chore["name"] for chore in response.json()] == ["Clean toilets"]
    after = client.get("/chores/Clean toilets").json()
    assert after["status"] == "Not started"
    assert after["completed_on"] is None


def test_reset_leaves_a_chore_alone_in_the_same_week(client):
    _finish(client, "Clean toilets", "Weekly", MONDAY)
    response = client.post(f"/chores/reset?today={TUESDAY}")
    assert response.json() == []
    assert client.get("/chores/Clean toilets").json()["status"] == "Done"


def test_reset_never_touches_chores_that_do_not_repeat(client):
    _finish(client, "Paint fence", "None", MONDAY)
    response = client.post(f"/chores/reset?today={NEXT_MONDAY}")
    assert response.json() == []
    assert client.get("/chores/Paint fence").json()["status"] == "Done"


def test_reset_lists_reset_chores_sorted_by_name(client):
    _finish(client, "Water trees", "Weekly", MONDAY)
    _finish(client, "Clean toilets", "Weekly", MONDAY)
    response = client.post(f"/chores/reset?today={NEXT_MONDAY}")
    assert [chore["name"] for chore in response.json()] == [
        "Clean toilets",
        "Water trees",
    ]


def test_reset_without_a_date_uses_todays_date(client):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    _finish(client, "Clean dog bowl", "Daily", yesterday)
    response = client.post("/chores/reset")
    assert [chore["name"] for chore in response.json()] == ["Clean dog bowl"]


def test_reset_with_bad_date_is_rejected(client):
    response = client.post("/chores/reset?today=soon")
    assert response.status_code == 422


# ---- saving to the database ----


def _saved():
    """What is currently in the database, as {name: chore}."""
    return {chore.name: chore for chore in _load_saved()}


def _load_saved():
    loaded = api.store.load()
    return [chore for status in Status for chore in loaded.by_status(status)]


def test_added_chore_is_saved(client):
    client.post("/chores", json={"name": "Water trees", "repeat": "Weekly"})
    assert "Water trees" in _saved()


def test_status_change_is_saved(client):
    client.post("/chores", json={"name": "Water trees"})
    client.put("/chores/Water trees/status?today=2026-12-21", json={"status": "Done"})
    saved = _saved()["Water trees"]
    assert saved.status == Status.DONE
    assert saved.completed_on.isoformat() == "2026-12-21"


def test_assignee_change_is_saved(client):
    client.post("/chores", json={"name": "Water trees"})
    client.put("/chores/Water trees/assignee", json={"assignee": "Ryan"})
    assert _saved()["Water trees"].assignee == "Ryan"


def test_reset_is_saved(client):
    client.post("/chores", json={"name": "Clean toilets", "repeat": "Weekly"})
    client.put("/chores/Clean toilets/status?today=2026-12-21", json={"status": "Done"})
    client.post("/chores/reset?today=2026-12-28")
    saved = _saved()["Clean toilets"]
    assert saved.status == Status.NOT_STARTED
    assert saved.completed_on is None


def test_a_rejected_request_does_not_change_the_database(client):
    client.post("/chores", json={"name": "Water trees"})
    client.post("/chores", json={"name": "Water trees"})  # duplicate, rejected
    client.put("/chores/Water trees/assignee", json={"assignee": "x" * 65})  # rejected
    saved = _saved()
    assert list(saved) == ["Water trees"]
    assert saved["Water trees"].assignee == "Unassigned"


def test_chores_come_back_after_a_restart(client, monkeypatch):
    client.post("/chores", json={"name": "Water trees", "assignee": "Ryan"})
    client.put("/chores/Water trees/status?today=2026-12-21", json={"status": "Done"})
    # Simulate a restart: the in-memory list is lost, then the app starts up.
    monkeypatch.setattr(api, "chore_list", ChoreList())
    with TestClient(api.app) as restarted:
        chores = restarted.get("/chores").json()
    assert chores == [
        {
            "name": "Water trees",
            "status": "Done",
            "assignee": "Ryan",
            "repeat": "None",
            "completed_on": "2026-12-21",
        }
    ]


# ---- the web page ----


def test_home_page_is_served_as_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "<title>Chores</title>" in response.text


def test_home_page_is_set_up_for_phones(client):
    page = client.get("/").text
    assert 'name="viewport"' in page
    assert "width=device-width" in page


def test_home_page_never_puts_chore_names_in_as_html(client):
    # Names are typed by people. The page must only show them as text, so it
    # must not use innerHTML anywhere.
    assert "innerHTML" not in client.get("/").text


def test_chore_name_with_a_slash_is_rejected(client):
    response = client.post("/chores", json={"name": "Vacuum / mop"})
    assert response.status_code == 400
    assert "/" in response.json()["detail"]
    assert client.get("/chores").json() == []