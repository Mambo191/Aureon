# system_flags.py
"""
System-wide flags for coordination between processes.
"""
import sqlite3
import time
from database.db import get_connection


def set_flag(key: str, value: str, conn: sqlite3.Connection = None):
    """
    Set a system flag with timestamp.

    Args:
        key: Flag name
        value: Flag value
        conn: Optional database connection
    """
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO system_flags (key, value, updated_at)
            VALUES (?, ?, ?)
        """, (key, value, time.time()))
        conn.commit()
    finally:
        if close_conn:
            conn.close()


def get_flag(key: str, default: str = None, conn: sqlite3.Connection = None) -> str:
    """
    Get a system flag value.

    Args:
        key: Flag name
        default: Default value if flag doesn't exist
        conn: Optional database connection

    Returns:
        str: Flag value or default
    """
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT value FROM system_flags WHERE key = ?
        """, (key,))
        result = cursor.fetchone()
        return result[0] if result else default
    finally:
        if close_conn:
            conn.close()


def clear_flag(key: str, conn: sqlite3.Connection = None):
    """
    Clear a system flag.

    Args:
        key: Flag name
        conn: Optional database connection
    """
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM system_flags WHERE key = ?
        """, (key,))
        conn.commit()
    finally:
        if close_conn:
            conn.close()


def is_vibe_due(conn: sqlite3.Connection = None) -> bool:
    """
    Check if a vibe check-in is due.

    Args:
        conn: Optional database connection

    Returns:
        bool: True if vibe is due
    """
    return get_flag("vibe_due", "0", conn) == "1"