import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Plus, Trash2, ChevronDown } from "lucide-react";

interface Todo {
  id: number;
  text: string;
  done: boolean;
  priority: "high" | "mid" | "low";
  due_date?: string;
}


const TodoList = () => {
  const [todos, setTodos] = useState<Todo[]>([]);
  const [expanded, setExpanded] = useState(true);
  const [newTask, setNewTask] = useState("");
  const [priority, setPriority] = useState<"high" | "mid" | "low">("mid");
  const [dueDate, setDueDate] = useState("");

  useEffect(() => {
      fetch("http://localhost:8000/todos")
        .then((res) => res.json())
        .then((data) => setTodos(data));
    }, []);

  const toggle = async (id: number) => {

    const res = await fetch(`http://localhost:8000/todos/${id}`, {
        method: "PUT",
    });

    const updated = await res.json();

    setTodos((t) =>
        t.map((x) => (x.id === id ? updated : x))
    );
  };

  const remove = async (id: number) => {

      await fetch(`http://localhost:8000/todos/${id}`, {
        method: "DELETE",
      });

      setTodos((t) => t.filter((x) => x.id !== id));
  };
  const add = async () => {
    if (!newTask.trim()) return;

    const res = await fetch("http://localhost:8000/todos", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        text: newTask,
        priority: priority,
        due_date: dueDate
      }),
    });

    const data = await res.json();

    setTodos((t) => [...t, data]);
    setNewTask("");
    setDueDate("");
    setPriority("mid");
  };

  return (
    <div className="space-y-3">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors"
      >
        <ChevronDown className={`w-3 h-3 transition-transform ${expanded ? "" : "-rotate-90"}`} />
        {todos.filter((t) => !t.done).length} remaining
      </button>

      <AnimatePresence>
        {expanded &&
          todos.map((todo) => (
            <motion.div
              key={todo.id}
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              className="flex items-center gap-2 group"
            >
              <button
                onClick={() => toggle(todo.id)}
                className={`w-4 h-4 rounded border flex-shrink-0 flex items-center justify-center transition-colors ${
                  todo.done
                    ? "bg-primary/20 border-primary/40"
                    : "border-muted-foreground/30 hover:border-primary/50"
                }`}
              >
                {todo.done && <div className="w-2 h-2 rounded-sm bg-primary" />}
              </button>

              <div className="flex flex-col flex-1">
                <span
                  className={`text-sm ${
                    todo.done ? "line-through text-muted-foreground/50" : "text-foreground/80"
                  }`}
                >
                  {todo.text}
                </span>

                <div className="flex gap-2 text-xs text-muted-foreground">

                  <span
                    className={`px-2 py-0.5 rounded ${
                      todo.priority === "high"
                        ? "bg-red-500/20 text-red-400"
                        : todo.priority === "mid"
                        ? "bg-yellow-500/20 text-yellow-400"
                        : "bg-green-500/20 text-green-400"
                    }`}
                  >
                    {todo.priority}
                  </span>

                  {todo.due_date && (
                    <span>
                      {new Date(todo.due_date).toLocaleString()}
                    </span>
                  )}

                </div>
              </div>
              <button
                onClick={() => remove(todo.id)}
                className="opacity-0 group-hover:opacity-100 transition-opacity"
              >
                <Trash2 className="w-3 h-3 text-destructive/60 hover:text-destructive" />
              </button>
            </motion.div>
          ))}
      </AnimatePresence>

      <div className="flex flex-col gap-2 pt-1">

        <input
          value={newTask}
          onChange={(e) => setNewTask(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && add()}
          placeholder="Add task..."
          className="text-sm bg-secondary/50 rounded-lg px-3 py-1.5 border border-border/40 focus:border-primary/40 focus:outline-none"
        />

        <div className="flex gap-2">

          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value as "high" | "mid" | "low")}
            className="text-xs bg-secondary/50 rounded-lg px-2 py-1 border border-border/40"
          >
            <option value="high">High</option>
            <option value="mid">Mid</option>
            <option value="low">Low</option>
          </select>

          <input
            type="datetime-local"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
            className="text-xs bg-secondary/50 rounded-lg px-2 py-1 border border-border/40"
          />

          <button
            onClick={add}
            className="p-1.5 rounded-lg bg-primary/15 hover:bg-primary/25"
          >
            <Plus className="w-4 h-4 text-primary" />
          </button>

        </div>

      </div>
    </div>
  );
};

export default TodoList;
