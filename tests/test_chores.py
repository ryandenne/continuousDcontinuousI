from datetime import date, datetime
from typing import Literal

import pytest

from app.chores import (
    ChoreList,
    ChoreNotFoundError,
    Repeat,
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
def test_add_rejects_empty_name(chores, bad_name: Literal[''] | Literal['   ']):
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
def test_empty_assignee_values_become_unassigned(chores, empty_value: None | Literal[''] | Literal['   '] | Literal['none'] | Literal['NONE'] | Literal['Null'] | Literal['unassigned']):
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
    with pytest.raises(ChoreNotFoundError, match="Add it to the list first."):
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

# --- repeating chores --------------------------------------------------------
# Windows: a day is a day, a week is Monday-Sunday, a month is a calendar month.
# A chore is due again when today is in a LATER window than the one it was
# finished in.

MONDAY = date(2026, 12, 21)
TUESDAY = date(2026, 12, 22)
WEDNESDAY = date(2026, 12, 23)
FRIDAY = date(2026, 12, 25)
SUNDAY = date(2026, 12, 27)
NEXT_MONDAY = date(2026, 12, 28)


def test_new_chore_does_not_repeat_by_default(chores):
    chore = chores.add("Water trees")
    assert chore.repeat == Repeat.NONE
    assert chore.completed_on is None


def test_add_with_repeat(chores):
    chore = chores.add("Vacuum bedroom 1", repeat=Repeat.WEEKLY)
    assert chore.repeat == Repeat.WEEKLY


def test_add_rejects_non_repeat_value(chores):
    with pytest.raises(TypeError):
        chores.add("Water trees", repeat="weekly")


def test_marking_done_records_the_date(chores):
    chores.add("Water trees")
    chore = chores.set_status("Water trees", Status.DONE, today=MONDAY)
    assert chore.completed_on == MONDAY


def test_leaving_done_clears_the_date(chores):
    chores.add("Water trees")
    chores.set_status("Water trees", Status.DONE, today=MONDAY)
    chore = chores.set_status("Water trees", Status.NOT_STARTED)
    assert chore.completed_on is None


def test_set_status_rejects_datetime(chores):
    chores.add("Water trees")
    with pytest.raises(TypeError):
        chores.set_status("Water trees", Status.DONE, today=datetime(2026, 1, 1, 9, 0))


def test_reset_due_rejects_datetime(chores):
    with pytest.raises(TypeError):
        chores.reset_due(datetime(2026, 1, 8, 9, 0))


# Weekly: the toilet scenario

def test_weekly_chore_resets_on_the_next_monday(chores):
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.set_status("Clean toilets", Status.DONE, today=MONDAY)
    reset = chores.reset_due(NEXT_MONDAY)
    assert [c.name for c in reset] == ["Clean toilets"]
    assert chores.get("Clean toilets").status == Status.NOT_STARTED
    assert chores.get("Clean toilets").completed_on is None


def test_weekly_chore_stays_done_through_sunday(chores):
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.set_status("Clean toilets", Status.DONE, today=MONDAY)
    assert chores.reset_due(SUNDAY) == []
    assert chores.get("Clean toilets").status == Status.DONE


def test_cleaning_again_mid_week_does_not_move_the_schedule(chores):
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.set_status("Clean toilets", Status.DONE, today=MONDAY)
    chores.set_status("Clean toilets", Status.DONE, today=FRIDAY)
    assert chores.get("Clean toilets").completed_on == MONDAY
    assert chores.reset_due(SUNDAY) == []
    assert [c.name for c in chores.reset_due(NEXT_MONDAY)] == ["Clean toilets"]


def test_cleaning_early_does_not_count_toward_the_new_week(chores):
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.set_status("Clean toilets", Status.DONE, today=MONDAY)
    chores.set_status("Clean toilets", Status.DONE, today=SUNDAY)  # extra clean
    reset = chores.reset_due(NEXT_MONDAY)
    assert [c.name for c in reset] == ["Clean toilets"]
    assert chores.get("Clean toilets").status == Status.NOT_STARTED


def test_late_cleaning_does_not_push_the_schedule_later(chores):
    # Due Monday Dec 28, but not done until Wednesday Dec 30.
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.set_status("Clean toilets", Status.DONE, today=date(2026, 12, 30))
    assert chores.reset_due(date(2027, 1, 3)) == []  # Sunday: same week
    assert [c.name for c in chores.reset_due(date(2027, 1, 4))] == ["Clean toilets"]


def test_done_again_in_a_later_week_before_reset_counts_for_that_week(chores):
    # reset_due was never run, so the chore is still "done" from last week.
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.set_status("Clean toilets", Status.DONE, today=MONDAY)
    chores.set_status("Clean toilets", Status.DONE, today=date(2026, 12, 30))
    assert chores.get("Clean toilets").completed_on == date(2026, 12, 30)
    assert chores.reset_due(date(2026, 12, 31)) == []
    assert [c.name for c in chores.reset_due(date(2027, 1, 4))] == ["Clean toilets"]


def test_weekly_window_spans_new_year(chores):
    # Thu Dec 31 2026 and Fri Jan 1 2027 are in the same Monday-Sunday week.
    chores.add("Clean toilets", repeat=Repeat.WEEKLY)
    chores.set_status("Clean toilets", Status.DONE, today=date(2026, 12, 31))
    assert chores.reset_due(date(2027, 1, 1)) == []
    assert chores.reset_due(date(2027, 1, 3)) == []
    assert [c.name for c in chores.reset_due(date(2027, 1, 4))] == ["Clean toilets"]


# Daily and monthly

def test_daily_chore_resets_the_next_day_not_the_same_day(chores):
    chores.add("Clean dog bowl", repeat=Repeat.DAILY)
    chores.set_status("Clean dog bowl", Status.DONE, today=MONDAY)
    assert chores.reset_due(MONDAY) == []
    assert [c.name for c in chores.reset_due(TUESDAY)] == ["Clean dog bowl"]


def test_monthly_chore_resets_on_the_first_of_the_next_month(chores):
    chores.add("Replace filter", repeat=Repeat.MONTHLY)
    chores.set_status("Replace filter", Status.DONE, today=date(2026, 1, 15))
    assert chores.reset_due(date(2026, 1, 31)) == []
    assert [c.name for c in chores.reset_due(date(2026, 2, 1))] == ["Replace filter"]


def test_monthly_chore_done_on_the_last_day_is_due_the_next_day(chores):
    # A known consequence of calendar months.
    chores.add("Replace filter", repeat=Repeat.MONTHLY)
    chores.set_status("Replace filter", Status.DONE, today=date(2026, 1, 31))
    assert [c.name for c in chores.reset_due(date(2026, 2, 1))] == ["Replace filter"]


def test_monthly_window_spans_new_year(chores):
    chores.add("Replace filter", repeat=Repeat.MONTHLY)
    chores.set_status("Replace filter", Status.DONE, today=date(2026, 12, 15))
    assert [c.name for c in chores.reset_due(date(2027, 1, 1))] == ["Replace filter"]


# What is never reset

def test_chore_without_repeat_is_never_reset(chores):
    chores.add("Clean gutters")
    chores.set_status("Clean gutters", Status.DONE, today=MONDAY)
    assert chores.reset_due(date(2027, 12, 21)) == []
    assert chores.get("Clean gutters").status == Status.DONE


def test_marking_a_one_off_chore_done_again_keeps_the_first_date(chores):
    chores.add("Clean gutters")
    chores.set_status("Clean gutters", Status.DONE, today=MONDAY)
    chores.set_status("Clean gutters", Status.DONE, today=date(2027, 6, 1))
    assert chores.get("Clean gutters").completed_on == MONDAY


def test_in_progress_chore_is_never_reset(chores):
    chores.add("Vacuum bedroom 1", repeat=Repeat.DAILY)
    chores.set_status("Vacuum bedroom 1", Status.IN_PROGRESS)
    assert chores.reset_due(date(2027, 1, 1)) == []
    assert chores.get("Vacuum bedroom 1").status == Status.IN_PROGRESS


def test_reset_keeps_the_assignee(chores):
    chores.add("Vacuum bedroom 1", "Ryan", repeat=Repeat.WEEKLY)
    chores.set_status("Vacuum bedroom 1", Status.DONE, today=MONDAY)
    chores.reset_due(NEXT_MONDAY)
    assert chores.get("Vacuum bedroom 1").assignee == "Ryan"


def test_reset_only_touches_chores_that_are_due(chores):
    chores.add("Daily chore", repeat=Repeat.DAILY)
    chores.add("Weekly chore", repeat=Repeat.WEEKLY)
    chores.set_status("Daily chore", Status.DONE, today=MONDAY)
    chores.set_status("Weekly chore", Status.DONE, today=MONDAY)
    reset = chores.reset_due(WEDNESDAY)
    assert [c.name for c in reset] == ["Daily chore"]
    assert chores.get("Weekly chore").status == Status.DONE

def test_reset_due_on_the_same_day_does_nothing(chores):
    chores.add("Weekly chore", repeat=Repeat.WEEKLY)
    chores.set_status("Weekly chore", Status.DONE, today=MONDAY)
    assert chores.reset_due(MONDAY) == []
    assert chores.get("Weekly chore").status == Status.DONE


def test_reset_due_with_a_date_before_completion_does_nothing(chores):
    chores.add("Weekly chore", repeat=Repeat.WEEKLY)
    chores.set_status("Weekly chore", Status.DONE, today=MONDAY)
    sunday_before = date(2026, 12, 20)
    assert chores.reset_due(sunday_before) == []
    assert chores.get("Weekly chore").status == Status.DONE
    assert chores.get("Weekly chore").completed_on == MONDAY

def test_ci_should_fail_on_purpose():
    assert 1 == 2