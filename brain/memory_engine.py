from database.db import get_connection
from time import time
import logging

class MemoryIdentifier:
    def __init__(self):
        self.MEMORY_THRESHOLD = 0.75
        self.KEYWORDS = {
            "IDENTITY": [
                "my name is",
                "i am called",
                "i'm called",
                "call me",
                "name's",
                "this is"
            ],
            "GOALS": ["i want to", "i plan to", "my goal is"],
            "RELATIONSHIPS": ["my friend", "my brother", "my sister", "my mom", "my dad"],
            "PROJECTS": ["i am building", "i'm working on", "my project"],
            "PREFERENCES": ["i like", "i prefer", "i love", "i hate"]
        }
        self.logger = logging.getLogger("memory_identifier")

    def analyze_memory(self, text: str) -> dict:
        text_lower = text.lower()
        try:
            for category, phrases in self.KEYWORDS.items():
                for phrase in phrases:
                    if phrase in text_lower:
                        summary = text.strip()
                        confidence = 0.85

                        result = {
                            "memory_candidate": True,
                            "category": category,
                            "summary": summary,
                            "confidence": confidence,
                        }

                        self.logger.debug(f"Memory candidate detected: {result}")
                        return result

            return {
                "memory_candidate": False,
                "category": "NONE",
                "summary": "",
                "confidence": 0.0,
            }

        except Exception as e:
            self.logger.error(f"Memory analysis failed: {e}")
            return {"memory_candidate": False, "category": "NONE", "summary": "", "confidence": 0.0}

    def request_permission(self, memory_obj: dict) -> bool:
        question = f"Should I remember that {memory_obj['summary']}? (y/n): "
        response = input(question).strip().lower()
        return response == "y"

    def store_memory(self, memory_obj: dict):
        """Stub storage"""
        self.logger.info(f"Memory stored (stub): {memory_obj}")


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


def store_memory_db(memory: dict):
    conn = get_connection()
    cursor = conn.cursor()
    last_updated = time()

    cursor.execute("""
        INSERT INTO user_memory (category, confidence, content, last_updated)
        VALUES (?, ?, ?, ?)
    """, (memory["category"], memory["confidence"], memory["summary"], last_updated))

    conn.commit()


def commit_memories(memories: list):
    for mem in memories:
        if mem["confidence"] >= 0.65:
            store_memory_db(mem)