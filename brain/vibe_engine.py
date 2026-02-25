from database.db import get_connection
from time import time

def classify_vibe(metrics: dict, focus: float) -> tuple[int, str]:
    """
    Returns: (energy_level 1–10, mental_state)
    """

    switching = metrics.get("app_switches", 0)
    backspaces = metrics.get("backspaces", 0)

    if focus > 0.80:
        return 8, "focused"

    if backspaces > 250:
        return 4, "mentally strained"

    if switching > 60:
        return 3, "scattered"

    if focus < 0.30:
        return 2, "fatigued"

    return 6, "stable"


def insert_user_vibe(conn, energy: int, state: str):
    cursor = conn.cursor()
    time_stamp = time()
    cursor.execute("""
        INSERT INTO user_vibes (timestamp, energy_level, focus_state)
        VALUES (?, ?, ?)
    """, (time_stamp, energy, state))
    conn.commit()


def update_user_vibe(metrics: dict, focus: float):
    conn = get_connection()
    energy, state = classify_vibe(metrics, focus)
    insert_user_vibe(conn, energy, state)
