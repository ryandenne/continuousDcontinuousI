"""A small chore tracker: chores with a status and an assignee."""

from dataclasses import dataclass
from enum import Enum

UNASSIGNED = "Unassigned"
MAX_ASSIGNEE_LENGTH = 64

# Inputs (in any capitalization) that mean "nobody is assigned".
_UNASSIGNED_ALIASES = {"", "none", "null", "unassigned"}


class Status(Enum):
    NOT_STARTED = "Not started"
    IN_PROGRESS = "In progress"
    DONE = "Done"


class ChoreNotFoundError(LookupError):
    """Raised when a chore name is not in the list."""


@dataclass
class Chore:
    name: str
    status: Status = Status.NOT_STARTED
    assignee: str = UNASSIGNED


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


class ChoreList:
    def __init__(self):
        self._chores = {}  # chore name -> Chore

    def add(self, name, assignee=None):
        name = _clean_name(name)
        if name in self._chores:
            raise ValueError(f"Chore '{name}' already exists.")
        chore = Chore(name=name, assignee=_clean_assignee(assignee))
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

    def set_status(self, name, status):
        if not isinstance(status, Status):
            raise TypeError("Status must be a Status value.")
        chore = self.get(name)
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