import os, json, time
from groq import Groq
from database.db import get_connection
from processor.check_processes import is_my_device_online

from brain.pipeline import process_logs

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "llama-3.1-8b-instant"


def fetch_recent_logs(conn, window=180):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT app_name, window_title, timestamp, duration
        FROM activity_logs
        WHERE CAST(timestamp AS REAL) > ?
        ORDER BY CAST(timestamp AS REAL) ASC
    """, (time.time() - window,))

    rows = cursor.fetchall()

    return [
        {
            "app": r[0],
            "title": r[1],
            "timestamp": float(r[2]),
            "duration": r[3]
        }
        for r in rows
    ]


def generate_local_insight(sessions, reasoning_text):
    total_time = sum(s["duration"] for s in sessions)

    if total_time == 0:
        return "Not enough usable activity to generate insight yet."

    return reasoning_text


def llm_reflection(sessions, reasoning_text):
    prompt = f"""
You are Aureon — a sharp, friendly productivity AI.

Use the structured session data and reasoning below to produce
a short, human, honest insight.

No guessing.
No hallucinating.
If unsure, say so.

Sessions:
{json.dumps(sessions, separators=(",", ":"))}

Reasoning:
{reasoning_text}

Respond in 2–4 short sentences.
Sound natural. Slight wit allowed.
"""

    completion = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=120
    )

    return completion.choices[0].message.content.strip()


def get_insight(analysis_payload: dict, fallback_text: str) -> str:
    conn = get_connection()
    raw_logs = fetch_recent_logs(conn)

    sessions, reasoning_text = process_logs(raw_logs)

    if not is_my_device_online():
        print("[OFFLINE RESPONSE]")
        return generate_local_insight(sessions, reasoning_text)

    try:
        return llm_reflection(sessions, reasoning_text)
    except Exception as e:
        print(f"[LLM FALLBACK] Cloud failed -> {e}")
        return generate_local_insight(sessions, reasoning_text)
