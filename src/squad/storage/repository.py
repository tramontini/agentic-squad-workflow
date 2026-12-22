"""Persist the task queue and execution state in SQLite."""

import sqlite3


def initialize(home):
    """Create the jobs table if it does not exist."""
    with sqlite3.connect(home / "queue.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS jobs(
          id INTEGER PRIMARY KEY, task TEXT, level INTEGER, base TEXT, sha TEXT,
          state TEXT DEFAULT 'QUEUED', cost REAL DEFAULT 0, seconds REAL DEFAULT 0,
          attempt INTEGER DEFAULT 0, pending INTEGER DEFAULT 0,
          feedback TEXT DEFAULT '', error TEXT DEFAULT '')""")


class Task:
    """Access the database record for one task."""

    def __init__(self, home, number):
        """Open a SQLite connection for the given task identifier."""
        self.id = number
        self.db = sqlite3.connect(home / "queue.db", timeout=30)
        self.db.row_factory = sqlite3.Row

    def row(self):
        """Return the latest task record or fail if it does not exist."""
        r = self.db.execute("SELECT * FROM jobs WHERE id=?", (self.id,)).fetchone()
        if not r:
            raise ValueError("Task not found")
        return r

    def save(self, **fields):
        """Update the supplied task fields in one transaction."""
        with self.db:
            keys = ",".join(k + "=?" for k in fields)
            self.db.execute(
                f"UPDATE jobs SET {keys} WHERE id=?", (*fields.values(), self.id)
            )
