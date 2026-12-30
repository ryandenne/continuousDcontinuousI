"""Saving and loading the chore list with SQLite.

SQLite is a library built into Python. The whole database is one file on
disk, so there is no server to install or run.
"""

import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import date

from app.chores import ChoreList, Repeat, Status

DEFAULT_DB_PATH = "chores.db"

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS chores (
    name         TEXT PRIMARY KEY,
    status       TEXT NOT NULL,
    assignee     TEXT NOT NULL,
    repeat       TEXT NOT NULL,
    completed_on TEXT
)
"""


def db_path():
    """Where the database file lives. The CHORES_DB variable overrides it."""
    return os.environ.get("CHORES_DB", DEFAULT_DB_PATH)


class ChoreStore:
    """Saves a ChoreList to a SQLite file and loads it back."""

    def __init__(self, path):
        # Creating a store does not touch the disk. The file is created the
        # first time something is loaded or saved.
        self.path = path
        self._lock = threading.Lock()

    @contextmanager
    def _transaction(self):
        connection = sqlite3.connect(self.path)
        try:
            with connection:  # commit if it works, roll back if it fails
                connection.execute(_CREATE_TABLE)
                yield connection
        finally:
            connection.close()

    def load(self):
        """Return a ChoreList built from the file (empty if there is none)."""
        chore_list = ChoreList()
        with self._transaction() as connection:
            rows = connection.execute(
                "SELECT name, status, assignee, repeat, completed_on FROM chores"
            ).fetchall()
        for name, status, assignee, repeat, completed_on in rows:
            chore = chore_list.add(name, assignee, Repeat(repeat))
            chore.status = Status(status)
            if completed_on is not None:
                chore.completed_on = date.fromisoformat(completed_on)
        return chore_list

    def save(self, chore_list):
        """Replace everything in the file with the current chores."""
        # The lock means two requests at the same moment cannot overwrite each
        # other with an out-of-date copy of the list.
        with self._lock:
            chores = [
                chore
                for status in Status
                for chore in chore_list.by_status(status)
            ]
            with self._transaction() as connection:
                connection.execute("DELETE FROM chores")
                connection.executemany(
                    "INSERT INTO chores VALUES (?, ?, ?, ?, ?)",
                    [
                        (
                            chore.name,
                            chore.status.value,
                            chore.assignee,
                            chore.repeat.value,
                            None
                            if chore.completed_on is None
                            else chore.completed_on.isoformat(),
                        )
                        for chore in chores
                    ],
                )