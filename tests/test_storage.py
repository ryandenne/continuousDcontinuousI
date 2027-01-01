import sqlite3
from datetime import date

import pytest

from app.chores import ChoreList, Repeat, Status
from app.storage import DEFAULT_DB_PATH, ChoreStore, db_path


@pytest.fixture
def store(tmp_path):
    return ChoreStore(tmp_path / "chores.db")


def _everything(chore_list):
    return [
        chore for status in Status for chore in chore_list.by_status(status)
    ]


def test_loading_a_missing_file_gives_an_empty_list(store):
    assert _everything(store.load()) == []


def test_creating_a_store_does_not_create_the_file(tmp_path):
    path = tmp_path / "chores.db"
    ChoreStore(path)
    assert not path.exists()


def test_saved_chores_load_back_the_same(store):
    chores = ChoreList()
    chores.add("Water trees", assignee="Ryan", repeat=Repeat.WEEKLY)
    chores.add("Wash dishes")
    store.save(chores)
    loaded = store.load()
    assert loaded.get("Water trees").assignee == "Ryan"
    assert loaded.get("Water trees").repeat == Repeat.WEEKLY
    assert loaded.get("Wash dishes").assignee == "Unassigned"
    assert loaded.get("Wash dishes").repeat == Repeat.NONE


def test_status_and_completion_date_survive_a_round_trip(store):
    chores = ChoreList()
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.add("Water trees")
    chores.set_status("Clean toilets", Status.DONE, today=date(2026, 12, 21))
    chores.set_status("Water trees", Status.IN_PROGRESS)
    store.save(chores)
    loaded = store.load()
    assert loaded.get("Clean toilets").status == Status.DONE
    assert loaded.get("Clean toilets").completed_on == date(2026, 12, 21)
    assert loaded.get("Water trees").status == Status.IN_PROGRESS
    assert loaded.get("Water trees").completed_on is None


def test_names_with_spaces_and_accents_survive(store):
    chores = ChoreList()
    chores.add("Vacuum living room")
    chores.add("Nettoyer la salle de bain à fond")
    store.save(chores)
    names = [chore.name for chore in _everything(store.load())]
    assert sorted(names) == ["Nettoyer la salle de bain à fond", "Vacuum living room"]


def test_saving_replaces_what_was_there_before(store):
    first = ChoreList()
    first.add("Water trees")
    first.add("Wash dishes")
    store.save(first)
    second = ChoreList()
    second.add("Wash dishes")
    store.save(second)
    names = [chore.name for chore in _everything(store.load())]
    assert names == ["Wash dishes"]


def test_saving_an_empty_list_empties_the_file(store):
    chores = ChoreList()
    chores.add("Water trees")
    store.save(chores)
    store.save(ChoreList())
    assert _everything(store.load()) == []


def test_a_second_store_on_the_same_file_sees_the_data(tmp_path):
    path = tmp_path / "chores.db"
    chores = ChoreList()
    chores.add("Water trees")
    ChoreStore(path).save(chores)
    assert ChoreStore(path).load().get("Water trees").name == "Water trees"


def test_unreadable_saved_data_fails_loudly(store):
    store.save(ChoreList())  # creates the table
    with sqlite3.connect(store.path) as connection:
        connection.execute(
            "INSERT INTO chores VALUES ('Water trees', 'Finished-ish', 'Ryan', 'None', NULL)"
        )
    with pytest.raises(ValueError):
        store.load()


def test_default_database_path(monkeypatch):
    monkeypatch.delenv("CHORES_DB", raising=False)
    assert db_path() == DEFAULT_DB_PATH == "chores.db"


def test_database_path_can_be_set_with_an_environment_variable(monkeypatch):
    monkeypatch.setenv("CHORES_DB", "chores-dev.db")
    assert db_path() == "chores-dev.db"