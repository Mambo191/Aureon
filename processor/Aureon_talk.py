from groq import Groq
import json
import os
import requests
from brain.pipeline import route_transcript
from brain.pipeline import process_logs
from database.db import get_connection
from brain.memory_engine import store_chat
from processor.check_processes import is_my_device_online

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "llama-3.1-8b-instant"
OLLAMA_MODEL = "smollm2:135m"

def get_current_window_context(conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT app_name, window_title
        FROM activity_logs
        ORDER BY CAST(timestamp AS REAL) DESC
        LIMIT 1
    """)
    row = cursor.fetchone()
    if not row:
        return {"app": "unknown", "title": ""}
    return {"app": row[0], "title": row[1]}

def get_recent_activity(conn, limit=5):
    cursor = conn.cursor()

    cursor.execute("""
        SELECT app_name
        FROM activity_logs
        ORDER BY CAST(timestamp AS REAL) DESC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()

    apps = []
    for r in rows:
        if r[0] not in apps:
            apps.append(r[0])

    return apps

def build_context_packet(conn, brain_state):
    context = get_current_window_context(conn)
    memories = load_user_memories(conn)
    recent_activity = get_recent_activity(conn)

    return {
        "live_context": context,
        "recent_activity": recent_activity,
        "user_memories": memories,
        "behavior_insight": brain_state.get("insight", ""),
        "patterns": brain_state.get("patterns", [])
    }

def load_recent_chat(limit=6):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT role, content
        FROM conversation_memory
        ORDER BY timestamp DESC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()

    return [
        {"role": r[0], "content": r[1]}
        for r in reversed(rows)
    ]

def chat_with_aureon(conn, user_input: str, history: list, brain_state: dict) -> str:
    context_packet = build_context_packet(conn, brain_state)

    context = context_packet["live_context"]
    memories = context_packet["user_memories"]
    insight = context_packet["behavior_insight"]
    patterns = context_packet["patterns"]
    recent_activity = context_packet["recent_activity"]

    system_prompt = f"""
    You are Aureon — a sharp, friendly, slightly witty productivity AI.

    SYSTEM CONTEXT
    --------------

    Current Activity:
    App: {context['app']}
    Window: {context['title']}

    Recent Apps Used:
    {recent_activity}

    User Memories:
    {memories}

    Behavior Insight:
    {insight}

    Behavior Patterns:
    {json.dumps(patterns)}

    Rules:
    - Speak naturally and casually.
    - Be concise.
    - Use memories only when relevant.
    - Never invent memories.
    - Light humor allowed.
    """

    messages = [{"role": "system", "content": system_prompt}]

    messages.extend(history[-6:])

    messages.append({"role": "user", "content": user_input})

    try:
        # if not is_my_device_online():
        #     response = requests.post(
        #         "http://localhost:11434/api/generate",
        #         json={
        #             "model": OLLAMA_MODEL,
        #             "prompt": system_prompt,
        #             "stream": False
        #         }
        #     )
        #     return response.json()["response"].strip()
        completion = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.6,
            max_tokens=180
        )
        response = completion.choices[0].message.content.strip()
        append_chat_history("user", user_input)
        append_chat_history("assistant", response)

        text = f"User: {user_input}\nAureon: {response}"
        store_chat(f"{messages[-1]['role']}", text)

        return response

    except Exception as e:
        print("LLM error:", e)
        return "My brain is buffering right now 😭 but I'm still tracking your productivity."


def offline_response(msg: str):

    prompt = f"""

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

def aureon_chat_loop(conn):
    print("\n  🧠 Aureon ready. Type 'exit' to return.\n")

    history = []

    while True:
        user_input = input("You: ").strip()

        if user_input.lower() in ("exit", "quit", "back"):
            print("\n  ↩️  Returning to main menu...\n")
            break

        # 🧠 ROUTE TRANSCRIPT (COMMAND / MEMORY)
        route_result = route_transcript(user_input)

        # If command executed → skip chat response
        if route_result == "command":
            continue

        # 🧠 Pull fresh brain state
        raw_logs = []  # lightweight for now
        brain_state = process_logs(raw_logs, confirm_memories=False)

        response = chat_with_aureon(
            conn,
            user_input,
            history,
            brain_state
        )

        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": response})

        print(f"\nAureon: {response}\n")

def aureon_chat_api(conn, user_input: str):

    history = load_txt_history()

    # command routing
    route_result = route_transcript(user_input)

    if route_result == "command":
        return "Command executed."

    raw_logs = []
    brain_state = process_logs(raw_logs, confirm_memories=False)

    response = chat_with_aureon(
        conn,
        user_input,
        history,
        brain_state
    )

    if not response:
        return "Aureon had no response fixing error as of now!"

    return response

def load_user_memories(conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT content FROM user_memory
        ORDER BY last_updated DESC
        LIMIT 10
    """)
    return [row[0] for row in cursor.fetchall()]

def load_txt_history(limit=6):

    history = []

    path = "raw_data/chat_history.txt"

    if not os.path.exists(path):
        return history

    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    lines = lines[-limit:]

    for line in lines:
        if "|" not in line:
            continue

        role, content = line.split("|", 1)

        history.append({
            "role": role.strip(),
            "content": content.strip()
        })

    return history

def append_chat_history(role, text):

    path = "raw_data/chat_history.txt"

    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{role}|{text}\n")