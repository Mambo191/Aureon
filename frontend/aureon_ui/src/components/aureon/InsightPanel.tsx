import { useEffect, useState } from "react";

const InsightPanel = () => {
  const [insight, setInsight] = useState("Loading insight...");

  useEffect(() => {
    fetch("http://localhost:8000/insight")
      .then(res => res.json())
      .then(data => setInsight(data.insight))
      .catch(() => setInsight("Could not load insight"));
  }, []);

  return (
    <div className="space-y-3">
      <p className="text-sm text-foreground/80 leading-relaxed">
        {insight}
      </p>

      <div className="flex gap-2">
        <span className="text-xs px-2 py-1 rounded-full bg-primary/10 text-primary">
          Deep Work ↑
        </span>

        <span className="text-xs px-2 py-1 rounded-full bg-warning/10 text-warning">
          Context Switch ↓
        </span>
      </div>
    </div>
  );
};

export default InsightPanel;