"""
Vibe-related database operations.
"""
import sqlite3
from typing import Optional, Dict, Any
from .db import get_connection


def insert_user_vibe(
        energy_level: int,
        focus_state: str,
        notes: Optional[str] = None,
        conn: Optional[sqlite3.Connection] = None
) -> None:
    """
    Insert user vibe data into user_vibes table.
    Can use existing connection or create new one.

    Args:
        energy_level: Energy level (integer, typically 1-10)
        focus_state: Focus state description string
        notes: Optional notes about the vibe
        conn: Optional existing database connection
    """
    close_connection = False
    if conn is None:
        conn = get_connection()
        close_connection = True

    try:
        import time
        timestamp = str(time.time())  # Current UNIX timestamp as string
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO user_vibes (timestamp, energy_level, focus_state, notes)
            VALUES (?, ?, ?, ?)
        """, (timestamp, energy_level, focus_state, notes))
        conn.commit()
    finally:
        if close_connection:
            conn.close()


def fetch_latest_user_vibe(
        conn: Optional[sqlite3.Connection] = None
) -> Optional[Dict[str, Any]]:
    """
    Fetch the most recent user vibe entry.
    Can use existing connection or create new one.

    Args:
        conn: Optional existing database connection

    Returns:
        Optional[Dict]: Dictionary with keys: timestamp, energy_level, focus_state, notes
        Returns None if no entries exist in the table
    """
    close_connection = False
    if conn is None:
        conn = get_connection()
        close_connection = True

    try:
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
    finally:
        if close_connection:
            conn.close()