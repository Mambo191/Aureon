import time
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psutil
import mss
from PIL import Image
import base64
from io import BytesIO


from processor.Aureon_talk import aureon_chat_api
from database.db import get_connection
from processor.summarize import get_insight_api
from processor.background_processes import background_loop
from brain.cognitive_loop import run_cognitive_loop
from brain.command_router import execute_input_safe

stop_event = threading.Event()

app = FastAPI()
latest_metrics = None

def analysis_loop():

    global latest_metrics

    while True:
        latest_metrics = get_insight_api()
        time.sleep(15)

# Allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
# Booting up system
system_started = False
@app.on_event("startup")
def start_aureon():
    global system_started

    if system_started:
        return
    system_started = True

    print("Starting Aureon background systems...")

    logger_thread = threading.Thread(
        target=background_loop,
        args=(stop_event,),
        daemon=True
    )

    loop_thread = threading.Thread(
        target=run_cognitive_loop,
        daemon=True
    )

    analysis_thread = threading.Thread(
        target=analysis_loop,
        daemon=True
    )

    logger_thread.start()
    loop_thread.start()
    analysis_thread.start()

    print("Aureon system running.")

# -------------------------
# CLEAN SHUTDOWN
# -------------------------

@app.on_event("shutdown")
def shutdown():
    print("Stopping Aureon...")
    stop_event.set()

# -------------------------
# DATA STORAGE
# -------------------------

class ChatMessage(BaseModel):
    message: str

class Todo(BaseModel):
    text: str
    priority: str = "medium"
    due_date: str | None = None

class CommandRequest(BaseModel):
    command: str

last_insight = None
last_generated = 0
CACHE_TIME = 20

# -------------------------
# ROOT
# -------------------------

@app.get("/")
def root():
    return {"message": "Aureon backend online"}

# -------------------------
# CHAT WITH AUREON
# -------------------------


@app.post("/chat")
def chat(msg: ChatMessage):

    text = msg.message.strip()

    response = ""

    # try command first
    try:
        handled = execute_input_safe(text)
        if handled:
            response = f"Executed command: {text}\n"
    except Exception as e:
        print("Command error:", e)

    conn = get_connection()
    response += aureon_chat_api(conn, text)

    if response is None:
        response += "Aureon did not respond"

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

    result = get_insight_api()

    last_insight = result
    last_generated = now
    conn.close()
    return last_insight

# Metrics for the Productivity meter
@app.get("/metrics")
def get_metrics():

    global latest_metrics

    if latest_metrics is None:
        latest_metrics = get_insight_api()

    result = latest_metrics

    return {
        "typing_intensity": result["current_metrics"].get("typing_intensity"),
        "friction_score": result["current_metrics"].get("friction_score"),
        "focus_stability": result["current_metrics"].get("focus_stability"),

        "baseline_level": result["baseline_level"],
        "state": result["detected_state"]["state"],
        "confidence": result["detected_state"]["confidence"],

        "recommendations": result["detected_state"]["recommendations"],

        "baseline_metrics": result["baseline_metrics"],
        "deltas": result["comparison"]["deltas"],
        "percent_changes": result["comparison"]["percent_changes"]
    }

# App Usage
@app.get("/app_usage")
def get_app_usage():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT app_name, SUM(duration)
        FROM activity_logs
        WHERE CAST(timestamp AS REAL) >= ?
        GROUP BY app_name
        ORDER BY SUM(duration) DESC
        LIMIT 5
    """, (time.time() - 3600 * 6,))  # last 6 hours

    rows = cursor.fetchall()

    conn.close()

    total = sum(r[1] for r in rows)

    apps = []

    for name, seconds in rows:

        percent = (seconds / total) * 100 if total else 0

        apps.append({
            "name": name,
            "seconds": seconds,
            "percent": percent
        })

    return apps

@app.get("/system_status")
def system_status():

    global latest_metrics

    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent

    if latest_metrics is None:
        latest_metrics = get_insight_api()

    state = latest_metrics["detected_state"]["state"]
    confidence = latest_metrics["detected_state"]["confidence"]

    return {
        "cpu": cpu,
        "ram": ram,
        "state": state,
        "confidence": confidence,
        "typing_intensity": latest_metrics["current_metrics"].get("typing_intensity", 0),
        "friction_score": latest_metrics["current_metrics"].get("friction_score", 0)
    }

@app.get("/focus_state")
def focus_state():

    global latest_metrics

    if latest_metrics is None:
        latest_metrics = get_insight_api()

    state = latest_metrics["detected_state"]["state"]
    confidence = latest_metrics["detected_state"]["confidence"]

    return {
        "focused": state == "flow_state",
        "score": int(confidence * 100),
        "state": state
    }

@app.post("/set_brightness")
def set_brightness(data:dict):

    val=data.get("value",100)

    import screen_brightness_control as sbc
    sbc.set_brightness(val)

    return {"ok":True}

@app.get("/cognitive_state")
def cognitive_state():
    global latest_metrics

    if latest_metrics is None:
        latest_metrics = get_insight_api()

    state = latest_metrics["detected_state"]["state"]
    confidence = latest_metrics["detected_state"]["confidence"]

    return {
        "state": state,
        "confidence": confidence,
        "focus": latest_metrics["current_metrics"].get("focus_stability", 0),
        "typing": latest_metrics["current_metrics"].get("typing_intensity", 0),
        "friction": latest_metrics["current_metrics"].get("friction_score", 0)
    }

@app.get("/cognitive_timeline")
def cognitive_timeline():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT timestamp, app_name
        FROM activity_logs
        ORDER BY timestamp DESC
        LIMIT 10
    """)

    rows = cursor.fetchall()
    conn.close()

    events = []

    for ts, app in rows:
        t = time.strftime("%H:%M", time.localtime(float(ts)))

        events.append({
            "time": t,
            "state": app.replace(".exe","").title()
        })

    events.reverse()

    return {"events": events}

@app.get("/context_switches")
def context_switches():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT app_name
        FROM activity_logs
        WHERE CAST(timestamp AS REAL) >= ?
        ORDER BY timestamp ASC
    """,(time.time()-3600,))

    rows = cursor.fetchall()
    conn.close()

    switches = 0
    prev = None

    for (app,) in rows:

        if prev and prev != app:
            switches += 1

        prev = app

    return {"switches": switches}

@app.get("/attention_radar")
def attention_radar():
    global latest_metrics

    if latest_metrics is None:
        latest_metrics = get_insight_api()

    sessions = latest_metrics.get("sessions", [])

    attention: dict[str, float] = {}

    for s in sessions:
        app = s.get("app", "unknown")
        dur = s.get("duration", 0)
        attention[app] = attention.get(app, 0) + dur

    total = sum(attention.values()) or 1

    result = [
        {"name": app.replace(".exe", ""), "value": (val / total) * 100}
        for app, val in attention.items()
    ]

    result.sort(key=lambda x: x["value"], reverse=True)

    return {"apps": result[:5]}

@app.get("/command")
def run_command(req: CommandRequest):

    cmd = req.command

    if cmd == "start_focus":
        # example: toggle system flag
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
                INSERT OR REPLACE INTO system_flags (key,value,updated_at)
                VALUES ('focus_mode','1',?)
            """, (time.time(),))
        conn.commit()
        conn.close()

    elif cmd == "complete_task":
        print("Task completion triggered")

    elif cmd == "break":
        print("Break session started")

    elif cmd == "mute_alerts":
        print("Alerts muted")

    return {"status": "ok", "command": cmd}

@app.get("/screenshot")
def screenshot():

    with mss.mss() as sct:

        monitor = sct.monitors[1]
        img = sct.grab(monitor)

        image = Image.frombytes("RGB", img.size, img.rgb)

        buffer = BytesIO()
        image.save(buffer, format="PNG")

        encoded = base64.b64encode(buffer.getvalue()).decode()

    return {"image": encoded}