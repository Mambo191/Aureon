from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from processor.Aureon_talk import aureon_chat_api
from database.db import get_connection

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

todos = []

chat_history = []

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
    return {"response": response}

# -------------------------
# TODO API
# -------------------------

@app.get("/todos")
def get_todos():
    return todos


@app.post("/todos")
def add_todo(todo: Todo):

    new_id = max([t["id"] for t in todos], default=0) + 1

    new_task = {
        "id": new_id,
        "text": todo.text,
        "done": False
    }

    todos.append(new_task)

    return new_task


@app.put("/todos/{todo_id}")
def toggle_todo(todo_id: int):

    for t in todos:
        if t["id"] == todo_id:
            t["done"] = not t["done"]
            return t

    return {"error": "not found"}


@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):

    global todos
    todos = [t for t in todos if t["id"] != todo_id]

    return {"status": "deleted"}