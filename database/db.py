"""
Handles all SQLite database setup and inserts.
Responsible for creating and writing logs
No business logic here, just database operations.
"""
from pathlib import Path
import sqlite3
import time
from typing import Optional, Dict, Any
from .schema import init_db

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "aureon.db"

# Initialize the database and schema on import
init_db(DB_PATH)


def get_connection() -> sqlite3.Connection:
    """
    Get a connection to the SQLite database.
    
    Returns:
        sqlite3.Connection: A connection to aureon.db
    """
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def insert_cadence_log(conn: sqlite3.Connection, keystrokes_count: int, backspace_count: int) -> None:
    """
    Insert cadence data into cadence_logs table.
    
    Args:
        conn: SQLite database connection
        keystrokes_count: Number of keystrokes
        backspace_count: Number of backspace presses
    """
    timestamp = str(time.time())  # Current UNIX timestamp as string
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO cadence_logs (timestamp, keystrokes_count, backspace_count)
        VALUES (?, ?, ?)
    """, (timestamp, keystrokes_count, backspace_count))
    conn.commit()


def insert_user_vibe(
        conn: sqlite3.Connection,
        energy_level: int,
        focus_state: str,
        notes: Optional[str] = None
) -> None:
    """
    Insert user vibe data into user_vibes table.

    Args:
        conn: SQLite database connection
        energy_level: Energy level (integer, typically 1-10)
        focus_state: Focus state description string
        notes: Optional notes about the vibe
    """
    timestamp = str(time.time())  # Current UNIX timestamp as string
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO user_vibes (timestamp, energy_level, focus_state, notes)
        VALUES (?, ?, ?, ?)
    """, (timestamp, energy_level, focus_state, notes))
    conn.commit()


def fetch_latest_user_vibe(conn: sqlite3.Connection) -> Optional[Dict[str, Any]]:
    """
    Fetch the most recent user vibe entry.

    Args:
        conn: SQLite database connection

    Returns:
        Optional[Dict]: Dictionary with keys: timestamp, energy_level, focus_state, notes
        Returns None if no entries exist in the table
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT timestamp, energy_level, focus_state, notes
        FROM user_vibes
        ORDER BY CAST(timestamp AS REAL) DESC
        LIMIT 1
    """)

    row = cursor.fetchone()

    if row is None:
        return None

    # Convert to dictionary with proper key names
    return {
        'timestamp': float(row[0]) if row[0] else None,
        'energy_level': row[1],
        'focus_state': row[2],
        'notes': row[3]
    }

