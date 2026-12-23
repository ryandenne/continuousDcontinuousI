"""A small chore tracker: chores with a status, an assignee and a repeat schedule."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

UNASSIGNED = "Unassigned"
MAX_ASSIGNEE_LENGTH = 64

# Inputs (in any capitalization) that mean "nobody is assigned".
_UNASSIGNED_ALIASES = {"", "none", "null", "unassigned"}


class Status(Enum):
    NOT_STARTED = "Not started"
    IN_PROGRESS = "In progress"
    DONE = "Done"


class Repeat(Enum):
    """How often a chore comes back.

    DAILY   - every calendar day
    WEEKLY  - every week, Monday through Sunday
    MONTHLY - every calendar month
    """

    NONE = "None"
    DAILY = "Daily"
    WEEKLY = "Weekly"
    MONTHLY = "Monthly"


class ChoreNotFoundError(LookupError):
    """Raised when a chore name is not in the list."""


@dataclass
class Chore:
    name: str
    status: Status = Status.NOT_STARTED
    assignee: str = UNASSIGNED
    repeat: Repeat = Repeat.NONE
    completed_on: date | None = None


def _clean_name(name):
    if not isinstance(name, str):
        raise TypeError("Chore name must be text.")
    name = name.strip()
    if not name:
        raise ValueError("Chore name cannot be empty.")
    return name


def _clean_assignee(assignee):
    if assignee is None:
        return UNASSIGNED
    if not isinstance(assignee, str):
        raise TypeError("Assignee must be text or None.")
    assignee = assignee.strip()
    if assignee.lower() in _UNASSIGNED_ALIASES:
        return UNASSIGNED
    if len(assignee) > MAX_ASSIGNEE_LENGTH:
        raise ValueError(
            f"Assignee name cannot be longer than {MAX_ASSIGNEE_LENGTH} "
            f"characters (got {len(assignee)})."
        )
    return assignee


def _check_date(value):
    # datetime is a kind of date, so it has to be rejected explicitly.
    if not isinstance(value, date) or isinstance(value, datetime):
        raise TypeError("Date must be a date (year, month, day).")
    return value


def _window(repeat, day):
    """The repeat window a date falls in.

    Windows can be compared: a larger value is a later window. Only compare
    windows made with the same `repeat`.
    """
    if repeat == Repeat.DAILY:
        return day
    if repeat == Repeat.WEEKLY:
        iso = day.isocalendar()  # ISO weeks run Monday through Sunday
        return (iso.year, iso.week)
    if repeat == Repeat.MONTHLY:
        return (day.year, day.month)
    raise ValueError("This chore does not repeat.")


def _is_later_window(repeat, day, earlier_day):
    """True if `day` falls in a later window than `earlier_day`."""
    if repeat == Repeat.NONE:
        return False
    return _window(repeat, day) > _window(repeat, earlier_day)


class ChoreList:
    def __init__(self):
        self._chores = {}  # chore name -> Chore

    def add(self, name, assignee=None, repeat=Repeat.NONE):
        name = _clean_name(name)
        if name in self._chores:
            raise ValueError(f"Chore '{name}' already exists.")
        if not isinstance(repeat, Repeat):
            raise TypeError("Repeat must be a Repeat value.")
        chore = Chore(
            name=name,
            assignee=_clean_assignee(assignee),
            repeat=repeat,
        )
        self._chores[name] = chore
        return chore

    def get(self, name):
        name = _clean_name(name)
        if name not in self._chores:
            raise ChoreNotFoundError(
                f"Chore '{name}' does not exist. "
                "Chore must be added to the list first."
            )
        return self._chores[name]

    def set_status(self, name, status, today=None):
        if not isinstance(status, Status):
            raise TypeError("Status must be a Status value.")
        today = date.today() if today is None else _check_date(today)
        chore = self.get(name)
        if status == Status.DONE:
            # Marking an already-done chore done again must not move its
            # schedule. The date only changes if it was never recorded, or if
            # today is in a later window (it was due again but not reset yet).
            if (
                chore.status != Status.DONE
                or chore.completed_on is None
                or _is_later_window(chore.repeat, today, chore.completed_on)
            ):
                chore.completed_on = today
        else:
            chore.completed_on = None
        chore.status = status
        return chore

    def assign(self, name, assignee):
        chore = self.get(name)
        chore.assignee = _clean_assignee(assignee)
        return chore

    def by_status(self, status):
        if not isinstance(status, Status):
            raise TypeError("Status must be a Status value.")
        matches = [c for c in self._chores.values() if c.status == status]
        return sorted(matches, key=lambda c: c.name)

    def reset_due(self, today):
        """Reset finished repeating chores whose window has ended.

        A chore is due again once `today` is in a later window (day, week or
        month) than the one it was finished in. Returns the chores that were
        reset, sorted by name.
        """
        today = _check_date(today)
        reset = []
        for chore in self._chores.values():
            if chore.status != Status.DONE or chore.completed_on is None:
                continue
            if _is_later_window(chore.repeat, today, chore.completed_on):
                chore.status = Status.NOT_STARTED
                chore.completed_on = None
                reset.append(chore)
        return sorted(reset, key=lambda c: c.name)