"""Everything that touches the SQLite database file lives here."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

# The database is ONE file in the project folder.
# The ASSISTANT_DB environment variable lets tests use a different file,
# so they never touch your real data.
DB_PATH = Path(os.getenv("ASSISTANT_DB", Path(__file__).with_name("assistant.db")))


def _connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row  # lets us read columns by name
    return connection


def init_db():
    """Create the tables if they don't exist yet. Safe to call many times."""
    with closing(_connect()) as connection:
        with connection:  # commits on success, rolls back on error
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    company    TEXT NOT NULL,
                    title      TEXT NOT NULL,
                    location   TEXT NOT NULL DEFAULT '',
                    job_link   TEXT NOT NULL DEFAULT '',
                    notes      TEXT NOT NULL DEFAULT '',
                    status     TEXT NOT NULL DEFAULT 'Applied',
                    applied_on TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    title    TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'Medium',
                    due_date TEXT NOT NULL DEFAULT '',
                    done     INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS notes (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    content    TEXT NOT NULL,
                    category   TEXT NOT NULL DEFAULT 'Other',
                    created_on TEXT NOT NULL
                );
                """
            )


def query(sql, params=()):
    """Run a SELECT. Returns a list of dicts, one per row.
    Always pass user values in params (the ? placeholders), never inside sql."""
    with closing(_connect()) as connection:
        return [dict(row) for row in connection.execute(sql, params).fetchall()]


def execute(sql, params=()):
    """Run an INSERT / UPDATE / DELETE. Returns the id of the inserted row."""
    with closing(_connect()) as connection:
        with connection:
            return connection.execute(sql, params).lastrowid
