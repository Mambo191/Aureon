from database.db import get_connection
from time import time
import re
import logging
from raw_data.matcher import KEYWORDS, PHRASE_WEIGHTS, EXTRACTORS

MEMORY_RULES = {
    "IDENTITY": "auto",
    "GOALS": "auto",
    "PROJECTS": "auto",
    "PREFERENCES": "auto",

    "RELATIONSHIPS": "ask",
    "PERSONAL": "ask",
    "EMOTIONAL": "ask"
}

class MemoryIdentifier:
    def __init__(self):
        self.MEMORY_THRESHOLD = 0.75
        self.KEYWORDS = KEYWORDS
        self.logger = logging.getLogger("memory_identifier")

    def analyze_memory(self, text: str) -> list[dict]:
        text_lower = text.lower()
        matches = []

        try:

            # KEYWORD MATCHING
            for category, phrases in self.KEYWORDS.items():
                for phrase in phrases:
                    if phrase in text_lower:
                        confidence = PHRASE_WEIGHTS.get(phrase, 0.5)

                        matches.append({
                            "memory_candidate": True,
                            "category": category,
                            "summary": text.strip(),
                            "confidence": confidence,
                            "type": "keyword"
                        })

            # REGEX EXTRACTION
            for category, patterns in EXTRACTORS.items():
                for pattern in patterns:
                    match = re.search(pattern, text_lower)

                    if match:
                        extracted_value = match.group(1)

                        matches.append({
                            "memory_candidate": True,
                            "category": category,
                            "summary": extracted_value,
                            "confidence": 0.8,
                            "type": "regex"
                        })

            return matches

        except Exception as e:
            self.logger.error(f"Memory analysis failed: {e}")
            return [{"memory_candidate": False, "category": "NONE", "summary": "", "confidence": 0.0}]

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
    SELECT 1 FROM user_memory
    WHERE content = ?
    """, (memory["summary"],))

    if cursor.fetchone():
        return

    cursor.execute("""
        INSERT INTO user_memory (category, confidence, content, last_updated)
        VALUES (?, ?, ?, ?)
    """, (memory["category"], memory["confidence"], memory["summary"], last_updated))

    conn.commit()

def store_chat(role, text):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO conversation_memory (role, content, timestamp)
        VALUES (?, ?, ?)
    """, (role, text, time()))

    conn.commit()


def commit_memories(memories: list):
    for mem in memories:
        category = mem.get("category") or mem.get("type", "GENERAL")
        summary = mem.get("summary") or mem.get("content", "")

        if mem["confidence"] < 0.65:
            continue

        rule = MEMORY_RULES.get(category, "ask")

        memory_obj = {
            "category": category,
            "summary": summary,
            "confidence": mem["confidence"]
        }

        if rule == "auto":
            store_memory_db(memory_obj)

        elif rule == "ask":
            if __name__ == "__main__":
                if MemoryIdentifier().request_permission(memory_obj):
                    store_memory_db(memory_obj)