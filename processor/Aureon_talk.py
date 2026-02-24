from groq import Groq
import os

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


def chat_with_aureon(conn, user_input: str, history: list) -> str:
    context = get_current_window_context(conn)

    app = context["app"]
    title = context["title"]

    system_prompt = f"""
You are Aureon — a sharp, friendly, slightly witty productivity AI.

User context:
- Active app: {app}
- Window title: {title}

Rules:
- Be natural, human, casual.
- Light humor allowed.
- If the user is procrastinating, gently call it out.
- If focused, encourage them.
- Be concise. No robotic explanations.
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

        response = chat_with_aureon(conn, user_input, history)
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": response})

        print(f"\nAureon: {response}\n")
