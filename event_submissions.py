"""Collection store for TEIN event submissions.

V1 uses SQLite from the Python standard library. Collection stays separate
from the published event feed, so unverified reports never appear publicly.
"""

import os
import sqlite3
from datetime import datetime, timezone

DEFAULT_DB_PATH = os.path.join("data", "tein_events.db")


def _db_path():
    return os.environ.get("EVENT_DB_PATH", DEFAULT_DB_PATH)


def _connect():
    path = _db_path()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def _ensure_schema(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS event_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            club TEXT,
            date TEXT NOT NULL,
            time TEXT,
            venue TEXT,
            description TEXT,
            registration_link TEXT,
            source_type TEXT NOT NULL,
            source_reference TEXT,
            proof_reference TEXT,
            submitted_by TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL
        )
        """
    )
    connection.commit()


def create_event_submission(data):
    """Store one unverified event submission and return its id."""
    connection = _connect()
    try:
        _ensure_schema(connection)
        cursor = connection.execute(
            """
            INSERT INTO event_submissions (
                title, club, date, time, venue, description,
                registration_link, source_type, source_reference,
                proof_reference, submitted_by, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                data["title"],
                data.get("club"),
                data["date"],
                data.get("time"),
                data.get("venue"),
                data.get("description"),
                data.get("registration_link"),
                data["source_type"],
                data.get("source_reference"),
                data.get("proof_reference"),
                data.get("submitted_by"),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()
