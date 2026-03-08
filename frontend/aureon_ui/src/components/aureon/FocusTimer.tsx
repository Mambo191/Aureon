import { useState, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import { Play, Pause, RotateCcw } from "lucide-react";

const FOCUS_DURATION = 25 * 60;

const FocusTimer = () => {
  const [seconds, setSeconds] = useState(FOCUS_DURATION);
  const [running, setRunning] = useState(false);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (running && seconds > 0) {
      intervalRef.current = setInterval(() => setSeconds((s) => s - 1), 1000);
    }
    return () => { if (intervalRef.current) clearInterval(intervalRef.current); };
  }, [running, seconds]);

  useEffect(() => {
    if (seconds === 0) setRunning(false);
  }, [seconds]);

  const reset = () => { setRunning(false); setSeconds(FOCUS_DURATION); };
  const progress = ((FOCUS_DURATION - seconds) / FOCUS_DURATION) * 100;
  const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
  const ss = String(seconds % 60).padStart(2, "0");

  return (
    <div className="flex flex-col items-center gap-4">
      <div className="relative w-32 h-32">
        <svg className="w-full h-full -rotate-90" viewBox="0 0 100 100">
          <circle cx="50" cy="50" r="44" fill="none" strokeWidth="6" className="stroke-secondary" />
          <motion.circle
            cx="50" cy="50" r="44" fill="none" strokeWidth="6"
            strokeLinecap="round"
            className="stroke-primary"
            style={{ filter: "drop-shadow(0 0 6px hsl(var(--primary) / 0.5))" }}
            strokeDasharray={276.46}
            animate={{ strokeDashoffset: 276.46 * (1 - progress / 100) }}
            transition={{ duration: 0.5 }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-2xl font-mono font-bold text-foreground">{mm}:{ss}</span>
        </div>
      </div>
      <div className="flex gap-2">
        <button
          onClick={() => setRunning(!running)}
          className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary/15 hover:bg-primary/25 text-primary text-sm font-medium transition-colors"
        >
          {running ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
          {running ? "Pause" : "Start"}
        </button>
        <button onClick={reset} className="p-2 rounded-lg bg-secondary hover:bg-secondary/80 transition-colors">
          <RotateCcw className="w-4 h-4 text-muted-foreground" />
        </button>
      </div>
    </div>
  );
};

export default FocusTimer;
