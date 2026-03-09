from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from processor.Aureon_talk import aureon_chat_api
from database.db import get_connection
from processor.summarize import generate_comprehensive_insight, compare_current_vs_baseline
import time

app = FastAPI()

# Allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# DATA STORAGE
# -------------------------

class ChatMessage(BaseModel):
    message: str

class Todo(BaseModel):
    text: str
    priority: str = "medium"
    due_date: str | None = None

last_insight = None
last_generated = 0
CACHE_TIME = 20

# -------------------------
# ROOT
# -------------------------

@app.get("/")
def root():
    return {"status": "Aureon backend running"}

# -------------------------
# CHAT WITH AUREON
# -------------------------

@app.post("/chat")
def chat(msg: ChatMessage):
    conn = get_connection()
    response = aureon_chat_api(conn, msg.message)
    if response is None:
        response = "Aureon didn't respond"
    conn.close()
    return {"response": response}

# -------------------------
# TODO API
# -------------------------

@app.get("/todos")
def get_todos():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, text, done, priority, due_date
        FROM todos
        ORDER BY id DESC
    """)

    rows = cursor.fetchall()

    todos = [
        {
            "id": r[0],
            "text": r[1],
            "done": bool(r[2]),
            "priority": r[3],
            "due_date": r[4]
        }
        for r in rows
    ]
    conn.close()

    return todos


@app.post("/todos")
def add_todo(todo: Todo):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO todos (text, done, priority, due_date, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        todo.text,
        0,
        todo.priority,
        todo.due_date,
        time.time()
    ))

    conn.commit()

    new_id = cursor.lastrowid
    conn.close()
    return {
        "id": new_id,
        "text": todo.text,
        "done": False,
        "priority": todo.priority,
        "due_date": todo.due_date
    }


@app.put("/todos/{todo_id}")
def toggle_todo(todo_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE todos
        SET done = NOT done
        WHERE id = ?
    """, (todo_id,))

    conn.commit()

    cursor.execute("""
        SELECT id, text, done, priority, due_date
        FROM todos
        WHERE id = ?
    """, (todo_id,))

    r = cursor.fetchone()
    conn.close()

    return {
        "id": r[0],
        "text": r[1],
        "done": bool(r[2]),
        "priority": r[3],
        "due_date": r[4]
    }


@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM todos
        WHERE id = ?
    """, (todo_id,))

    conn.commit()
    conn.close()

    return {"status": "deleted"}

# Insight API
@app.get("/insight")
def get_insight(minutes_window: int = 3):

    global last_insight, last_generated

    now = time.time()

    if last_insight and now - last_generated < CACHE_TIME:
        return last_insight

    conn = get_connection()

    end_time = time.time()
    start_time = end_time - (minutes_window * 60)

    result = generate_comprehensive_insight(conn, start_time, end_time)

    last_insight = result
    last_generated = now
    conn.close()
    return last_insight

# Metrics for the Productivity meter
@app.get("/metrics")
def get_metrics():
    conn = get_connection()
    try:
        comparison = compare_current_vs_baseline(conn, current_minutes=3)
        print({
            "typing_intensity": comparison.current_values["typing_intensity"],
            "friction_score": comparison.current_values["friction_score"],
            "focus_stability": comparison.current_values["focus_stability"],
            "timestamp": time.time()
        })
        return {
            "typing_intensity": comparison.current_values["typing_intensity"],
            "friction_score": comparison.current_values["friction_score"],
            "focus_stability": comparison.current_values["focus_stability"],
            "timestamp": time.time()
        }

    finally:
        conn.close()

get_metrics()