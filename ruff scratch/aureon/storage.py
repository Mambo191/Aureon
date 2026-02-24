"""
Simple local storage for Aureon using SQLite.

This is intentionally minimal and beginner-friendly:
- One file-based SQLite database
- Basic tables matching the core metadata structures
- Helper functions to initialize the database

In the MVP, we only need enough to:
- Store vibe checks
- Store task intents and outcomes
"""

import sqlite3
from pathlib import Path

DB_PATH = Path("aureon.db")


def get_connection() -> sqlite3.Connection:
    """Return a connection to the local SQLite database."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """
    Create tables if they don't exist yet.

    This can be safely called every time the app starts.
    """

    conn = get_connection()
    cur = conn.cursor()

    # Tasks the user *intends* to do.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS task_intent (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            planned_start TEXT NOT NULL,
            planned_duration_minutes INTEGER NOT NULL,
            description TEXT NOT NULL
        );
        """
    )

    # What actually happened for each task.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS task_outcome (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_intent_id INTEGER NOT NULL,
            actual_start TEXT NOT NULL,
            actual_end TEXT NOT NULL,
            completed INTEGER NOT NULL,
            subjective_difficulty INTEGER,
            notes TEXT DEFAULT '',
            FOREIGN KEY(task_intent_id) REFERENCES task_intent(id)
        );
        """
    )

    # Periodic vibe checks.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vibe_check (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            energy INTEGER NOT NULL,
            vibe TEXT NOT NULL,
            related_task_intent_id INTEGER,
            FOREIGN KEY(related_task_intent_id) REFERENCES task_intent(id)
        );
        """
    )

    conn.commit()
    conn.close()



