import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send } from "lucide-react";

interface Message {
  id: number;
  text: string;
  from: "user" | "aureon";
}

const MiniChat = () => {
  const [messages, setMessages] = useState<Message[]>([
    { id: 1, text: "Hey u back huh", from: "aureon" },
  ]);
  const [input, setInput] = useState("");

  const send = async () => {
      if (!input.trim()) return;

      const userMsg: Message = {
        id: Date.now(),
        text: input.trim(),
        from: "user",
      };

      setMessages((m) => [...m, userMsg]);

      const userText = input.trim();
      setInput("");

      try {
        const res = await fetch("http://localhost:8000/chat", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ message: userText }),
        });

        const data = await res.json();

        setMessages((m) => [
          ...m,
          {
            id: Date.now() + 1,
            text: data.response,
            from: "aureon",
          },
        ]);
      } catch {
        setMessages((m) => [
          ...m,
          {
            id: Date.now() + 1,
            text: "Backend not responding.",
            from: "aureon",
          },
        ]);
      }
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="h-36 overflow-y-auto space-y-2 pr-1 scrollbar-thin">
        <AnimatePresence>
          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className={`text-sm px-3 py-2 rounded-xl max-w-[85%] ${
                msg.from === "aureon"
                  ? "bg-secondary text-foreground/80"
                  : "bg-primary/15 text-primary ml-auto"
              }`}
            >
              {msg.text}
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
      <div className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Ask Aureon..."
          className="flex-1 text-sm bg-secondary/50 rounded-lg px-3 py-1.5 border border-border/40 focus:border-primary/40 focus:outline-none placeholder:text-muted-foreground/40"
        />
        <button onClick={send} className="p-2 rounded-lg bg-primary/15 hover:bg-primary/25 transition-colors">
          <Send className="w-4 h-4 text-primary" />
        </button>
      </div>
    </div>
  );
};

export default MiniChat;
