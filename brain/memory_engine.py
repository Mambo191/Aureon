from database.db import get_connection
from time import time


def extract_memories(sessions: list) -> list[dict]:
    """
    Turns session patterns into memory candidates.
    """
    memories = []

    study_time = sum(s["duration"] for s in sessions if s["context"] == "study")
    work_time = sum(s["duration"] for s in sessions if s["context"] == "work")
    entertainment_time = sum(s["duration"] for s in sessions if s["context"] == "entertainment")

    total = study_time + work_time + entertainment_time

    if total == 0:
        return []

    if study_time / total > 0.55:
        memories.append({
            "type": "habit",
            "confidence": 0.75,
            "content": "User spends most of their time studying, especially technical subjects."
        })

    if work_time > study_time and work_time > entertainment_time:
        memories.append({
            "type": "habit",
            "confidence": 0.7,
            "content": "User is currently focused on project-based work."
        })

    if entertainment_time / total > 0.5:
        memories.append({
            "type": "preference",
            "confidence": 0.6,
            "content": "User tends to relax using media and entertainment."
        })

    return memories


def store_memory(memory: dict):
    conn = get_connection()
    cursor = conn.cursor()
    last_updated = time()

    cursor.execute("""
        INSERT INTO user_memory (category, confidence, content, last_updated)
        VALUES (?, ?, ?, ?)
    """, (memory["type"], memory["confidence"], memory["content"], last_updated))

    conn.commit()


def commit_memories(memories: list):
    for mem in memories:
        if mem["confidence"] >= 0.65:
            store_memory(mem)
