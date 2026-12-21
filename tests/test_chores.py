import pytest

from app.chores import (
    ChoreList,
    ChoreNotFoundError,
    Status,
    UNASSIGNED,
)


@pytest.fixture
def chores():
    """A fresh, empty ChoreList for each test."""
    return ChoreList()


# --- adding chores -----------------------------------------------------------

def test_add_creates_chore_with_defaults(chores):
    chore = chores.add("Water trees")
    assert chore.name == "Water trees"
    assert chore.status == Status.NOT_STARTED
    assert chore.assignee == UNASSIGNED


def test_add_with_assignee(chores):
    chore = chores.add("Vacuum bedroom 1", "Ryan")
    assert chore.assignee == "Ryan"


def test_add_trims_whitespace_from_name(chores):
    chores.add("  Wash dishes  ")
    assert chores.get("Wash dishes").name == "Wash dishes"


@pytest.mark.parametrize("bad_name", ["", "   "])
def test_add_rejects_empty_name(chores, bad_name):
    with pytest.raises(ValueError, match="cannot be empty"):
        chores.add(bad_name)


def test_add_rejects_duplicate_name(chores):
    chores.add("Water trees")
    with pytest.raises(ValueError, match="already exists"):
        chores.add("Water trees")


def test_names_are_case_sensitive(chores):
    # Documents a decision: these count as two different chores.
    chores.add("Vacuum bedroom 1")
    chores.add("vacuum bedroom 1")
    assert len(chores.by_status(Status.NOT_STARTED)) == 2


# --- assignees ---------------------------------------------------------------

@pytest.mark.parametrize("empty_value", [None, "", "   ", "none", "NONE", "Null", "unassigned"])
def test_empty_assignee_values_become_unassigned(chores, empty_value):
    chores.add("Water trees", "Ryan")
    chore = chores.assign("Water trees", empty_value)
    assert chore.assignee == UNASSIGNED


def test_assign_changes_assignee(chores):
    chores.add("Water trees")
    chores.assign("Water trees", "Rachel")
    assert chores.get("Water trees").assignee == "Rachel"


# --- chores that do not exist ------------------------------------------------

def test_get_missing_chore_raises(chores):
    with pytest.raises(ChoreNotFoundError, match="does not exist"):
        chores.get("Nope")


def test_assign_missing_chore_raises(chores):
    with pytest.raises(ChoreNotFoundError, match="must be added to the list"):
        chores.assign("Nope", "Ryan")


def test_set_status_missing_chore_raises(chores):
    with pytest.raises(ChoreNotFoundError):
        chores.set_status("Nope", Status.DONE)


# --- statuses ----------------------------------------------------------------

def test_set_status_rejects_plain_string(chores):
    chores.add("Water trees")
    with pytest.raises(TypeError):
        chores.set_status("Water trees", "done")


def test_done_chore_can_be_reset_to_not_started(chores):
    chores.add("Vacuum bedroom 1")
    chores.set_status("Vacuum bedroom 1", Status.DONE)
    chores.set_status("Vacuum bedroom 1", Status.NOT_STARTED)
    assert chores.get("Vacuum bedroom 1").status == Status.NOT_STARTED


# Version 1 leaves these rules open, so these tests document "anything goes".
def test_can_skip_straight_to_done(chores):
    chores.add("Water trees")
    chores.set_status("Water trees", Status.DONE)
    assert chores.get("Water trees").status == Status.DONE


def test_unassigned_chore_can_be_completed(chores):
    chores.add("Water trees")
    chores.set_status("Water trees", Status.DONE)
    assert chores.get("Water trees").assignee == UNASSIGNED


def test_done_chore_can_be_reassigned(chores):
    chores.add("Water trees", "Ryan")
    chores.set_status("Water trees", Status.DONE)
    chores.assign("Water trees", "Rachel")
    assert chores.get("Water trees").assignee == "Rachel"


# --- listing by status -------------------------------------------------------

def test_by_status_returns_only_matching_chores_sorted_by_name(chores):
    chores.add("Wash dishes")
    chores.add("Water trees")
    chores.add("Vacuum bedroom 1")
    chores.set_status("Water trees", Status.DONE)

    not_started = [c.name for c in chores.by_status(Status.NOT_STARTED)]
    done = [c.name for c in chores.by_status(Status.DONE)]

    assert not_started == ["Vacuum bedroom 1", "Wash dishes"]
    assert done == ["Water trees"]


def test_by_status_rejects_non_status(chores):
    with pytest.raises(TypeError):
        chores.by_status("done")

def test_by_status_separated_by_all(chores):
    chores.add("Wash dishes")
    chores.add("Water trees")
    chores.add("Vacuum bedroom 1")
    chores.set_status("Water trees", Status.DONE)
    chores.set_status("Wash dishes", Status.IN_PROGRESS)

    not_started = [c.name for c in chores.by_status(Status.NOT_STARTED)]
    in_progress = [c.name for c in chores.by_status(Status.IN_PROGRESS)]
    done = [c.name for c in chores.by_status(Status.DONE)]

    assert not_started == ["Vacuum bedroom 1"]
    assert in_progress == ["Wash dishes"]
    assert done == ["Water trees"]

# --- assignee length boundary ------------------------------------------------

def test_assignee_at_64_characters_is_accepted(chores):
    long_name = "x" * 64
    chore = chores.add("Water trees", long_name)
    assert chore.assignee == long_name


def test_assignee_over_64_characters_is_rejected(chores):
    with pytest.raises(ValueError, match="longer than 64"):
        chores.add("Water trees", "x" * 65)