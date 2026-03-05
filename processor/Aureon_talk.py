from groq import Groq
import json
import os
from brain.pipeline import route_transcript
from brain.pipeline import process_logs
from database.db import get_connection

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "llama-3.1-8b-instant"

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


def chat_with_aureon(conn, user_input: str, history: list, brain_state: dict) -> str:
    context = get_current_window_context(conn)
    stored_memories = load_user_memories(conn)
    app = context["app"]
    title = context["title"]

    system_prompt = f"""
You are Aureon — a sharp, friendly, slightly witty productivity AI.

LIVE USER CONTEXT:
- Active app: {app}
- Window title: {title}

COGNITIVE STATE:
Recent Insight:
{brain_state["insight"]}

Learned Memories:
{json.dumps(brain_state["memories"], indent=2)}

Behavior Patterns:
{json.dumps(brain_state["patterns"], indent=2)}

Known User Facts:
{stored_memories}

Rules:
- Use memories naturally when relevant.
- Never invent memories.
- Speak casually and human-like.
- Be concise.
"""

    messages = [{"role": "system", "content": system_prompt}]

    # Only keep last 6 messages → token efficiency + speed
    messages.extend(history[-6:])

    messages.append({"role": "user", "content": user_input})

    try:
        completion = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.6,
            max_tokens=180
        )

        return completion.choices[0].message.content.strip()

    except Exception:
        return "Lowkey offline rn 😭 but I'm still watching your grind. Keep pushing."


    except Exception as e:
        return "Lowkey offline rn 😭 but I'm still watching your grind. Keep pushing."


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

def load_user_memories(conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT content FROM user_memory
        ORDER BY last_updated DESC
        LIMIT 10
    """)
    return [row[0] for row in cursor.fetchall()]