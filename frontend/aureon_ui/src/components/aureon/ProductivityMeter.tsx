import { useEffect, useState } from "react";
import { AreaChart, Area, ResponsiveContainer } from "recharts";

const ProductivityMeter = () => {

  const [focusPercent, setFocusPercent] = useState(0);
  const [focusedHours, setFocusedHours] = useState(0);
  const [distractedHours, setDistractedHours] = useState(0);
  const [history, setHistory] = useState<any[]>([]);

  useEffect(() => {

    const load = () => {

      fetch("http://localhost:8000/metrics")
        .then(res => res.json())
        .then(data => {

          const stability = data.focus_stability || 0;

          const percent = Math.min(100, Math.round(stability * 4));

          setFocusPercent(percent);

          const focused = (percent / 100) * 6;
          const distracted = 6 - focused;

          setFocusedHours(focused.toFixed(1));
          setDistractedHours(distracted.toFixed(1));

          setHistory(h => [
            ...h.slice(-20),
            { value: percent }
          ]);

        });
    };

    load();
    const interval = setInterval(load, 10000);

    return () => clearInterval(interval);

  }, []);

  return (
    <div className="space-y-4">

      <div className="flex items-end justify-between">
        <span className="text-4xl font-bold text-gradient-primary font-mono">
          {focusPercent}%
        </span>
        <span className="text-xs text-muted-foreground">
          Focus Rate
        </span>
      </div>

      <div className="h-16">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={history}>
            <Area
              type="monotone"
              dataKey="value"
              stroke="hsl(var(--primary))"
              fill="hsl(var(--primary) / 0.2)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="flex justify-between text-xs text-muted-foreground">
        <span>{focusedHours}h focused</span>
        <span>{distractedHours}h distracted</span>
      </div>

    </div>
  );
};

export default ProductivityMeter;