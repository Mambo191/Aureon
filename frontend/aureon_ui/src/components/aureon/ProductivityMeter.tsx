import { useEffect, useState } from "react";
import { AreaChart, Area, ResponsiveContainer } from "recharts";

const ProductivityMeter = () => {

  const [focusPercent, setFocusPercent] = useState(0);
  const [focusedHours, setFocusedHours] = useState(0);
  const [distractedHours, setDistractedHours] = useState(0);
  const [typing, setTyping] = useState(0)
  const [friction, setFriction] = useState(0)
  const [history, setHistory] = useState<any[]>([]);


  useEffect(() => {

    const load = async()=>{

      const res = await fetch("http://localhost:8000/metrics")
      const data = await res.json()

      const percent = Math.round((data.focus_stability || 0) * 10)

      setFocusPercent(percent)

      setTyping(data.typing_intensity || 0)

      setFriction(data.friction_score || 0)

      setHistory(h=>[
        ...h.slice(-30),
        {value:percent}
      ])

    }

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

      <div className="grid grid-cols-2 gap-2 text-xs">

        <div className="bg-secondary p-2 rounded">
          <div>Typing Intensity</div>
          <div className="font-mono">{typing.toFixed(1)}</div>
        </div>

        <div className="bg-secondary p-2 rounded">
          <div>Friction</div>
          <div className="font-mono">{friction.toFixed(3)}</div>
        </div>

      </div>

    </div>
  );
};

export default ProductivityMeter;