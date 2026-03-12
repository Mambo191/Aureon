import { motion } from "framer-motion";
import { Activity } from "lucide-react";
import { useEffect, useState } from "react";

interface DynamicIslandProps {
  onClick: () => void;
  isFocused: boolean; // passed from Index
}

const DynamicIsland = ({ onClick, isFocused }: DynamicIslandProps) => {
  const [score, setScore] = useState(0);

  useEffect(() => {
  const load = async () => {
    try {
      const res = await fetch("http://localhost:8000/focus_state");
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      const data = await res.json();

      // Safe checks
      if (typeof data.score === "number") setScore(data.score);
      else setScore(0);

      // Optional: sync isFocused with server
      if (typeof data.focused === "boolean") setIsFocused(data.focused);

    } catch (err) {
      console.warn("Failed to fetch focus_state:", err);
      setScore(0);       // fallback score
      setIsFocused(false); // fallback focus state
    }
  };

  load();
  const interval = setInterval(load, 5000);
  return () => clearInterval(interval);
}, []);

  return (
    <motion.button
      onClick={onClick}
      initial={{ scale: 0, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      className="fixed bottom-4 right-4 sm:bottom-6 sm:right-6 glass-panel glow-border interactive rounded-2xl px-4 sm:px-5 py-3 flex items-center gap-3 cursor-pointer z-50 pointer-events-auto"
      style={{ maxWidth: "calc(100vw - 2rem)", WebkitAppRegion: "no-drag" }}
      onClick={onClick}
    >
      <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center">
        <Activity className="w-4 h-4 text-primary" />
      </div>
      <div className="text-left truncate">
        <div className="text-xs font-bold tracking-wider text-gradient-primary truncate">AUREON</div>
        <div
          className="text-[10px] font-medium truncate"
          style={{ color: isFocused ? "hsl(var(--success))" : "hsl(var(--warning))" }}
        >
          {isFocused ? `Focused • ${score || 0}%` : `Distracted • ${score || 0}%`}
        </div>
      </div>
    </motion.button>
  );
};

export default DynamicIsland;