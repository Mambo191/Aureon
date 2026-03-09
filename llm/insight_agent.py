import os, json, time
from groq import Groq
from database.db import get_connection
from processor.check_processes import is_my_device_online
import requests
from brain.pipeline import process_logs

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "llama-3.1-8b-instant"
OLLAMA_MODEL = "smollm2:135m"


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


def generate_local_insight(brain_state):
    total_time = sum(s["duration"] for s in brain_state["sessions"])

    if total_time == 0:
        return "Not enough usable activity to generate insight yet."

    return brain_state["insight"]


def llm_reflection(brain_state):
    prompt = f"""
You are Aureon — a sharp, friendly productivity AI.

Use ONLY the provided cognitive data.
Do not invent activity.

Produce a short honest reflection about the user's recent behavior.

--- Cognitive State ---

Sessions:
{json.dumps(brain_state["sessions"], separators=(",", ":"))}

Metrics:
{json.dumps(brain_state["metrics"], separators=(",", ":"))}

Learned Memories:
{json.dumps(brain_state["memories"], separators=(",", ":"))}

Behavior Patterns:
{json.dumps(brain_state["patterns"], separators=(",", ":"))}

Reasoning Summary:
{brain_state["insight"]}

---

Rules:
- 2–4 sentences
- Natural human tone
- Slight wit allowed
- No hallucination
- If weak data, admit uncertainty
"""

    completion = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=120
    )

    return completion.choices[0].message.content.strip()

def local_llm_reflection(brain_state):

    prompt = f"""
You are Aureon, a productivity AI.

Analyze this activity summary and produce a short reflection.

Sessions:
{json.dumps(brain_state["sessions"])}

Metrics:
{json.dumps(brain_state["metrics"])}

Reasoning:
{brain_state["insight"]}

Rules:
- 2 to 3 sentences
- Honest
- You MUST only reference activities present in the session data.
- If data is unclear, say so instead of guessing.
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }
    )

    return response.json()["response"].strip()


def get_insight(analysis_payload: dict, fallback_text: str) -> str:
    conn = get_connection()
    raw_logs = fetch_recent_logs(conn)

    brain_state = process_logs(raw_logs)
    sessions = brain_state["sessions"]
    reasoning_text = brain_state["insight"]

    if not is_my_device_online():
        print("[OFFLINE RESPONSE]")
        try:
            return local_llm_reflection(brain_state)
        except Exception as e:
            print(f"[LOCAL MODEL FAILED] {e}")
            return generate_local_insight(brain_state)
    try:
        return llm_reflection(brain_state)
    except Exception as e:
        print(f"[LLM FALLBACK] Cloud failed -> {e}")
        return generate_local_insight(brain_state)
