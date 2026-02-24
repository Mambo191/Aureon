from database.db import get_connection


def detect_time_pattern(sessions: list):
    night_sessions = [s for s in sessions if 20 <= s.get("hour", 12) <= 2]

    if len(night_sessions) >= 5:
        return {
            "type": "habit",
            "confidence": 0.75,
            "content": "User is most productive during late evening or night hours."
        }

    return None


def detect_learning_style(sessions: list):
    video_sessions = [s for s in sessions if "vlc" in s["app"].lower()]

    if len(video_sessions) >= 4:
        return {
            "type": "preference",
            "confidence": 0.7,
            "content": "User learns best through video-based material."
        }

    return None


def extract_behavior_patterns(sessions: list) -> list:
    memories = []

    time_pattern = detect_time_pattern(sessions)
    if time_pattern:
        memories.append(time_pattern)

    learning_pattern = detect_learning_style(sessions)
    if learning_pattern:
        memories.append(learning_pattern)

    return memories


def store_patterns(patterns: list):
    conn = get_connection()
    cursor = conn.cursor()

    for mem in patterns:
        cursor.execute("""
            INSERT INTO user_memory (memory_type, confidence, content)
            VALUES (?, ?, ?)
        """, (mem["type"], mem["confidence"], mem["content"]))

    conn.commit()
