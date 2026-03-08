import { useEffect, useState } from "react";

const InsightPanel = () => {

  const [insight, setInsight] = useState("Loading insight...");
  const [state, setState] = useState("");
  const [confidence, setConfidence] = useState(0);

  useEffect(() => {

    const load = () => {
      fetch("http://localhost:8000/insight")
        .then(res => res.json())
        .then(data => {
          setInsight(data.insight);
          setState(data.state);
          setConfidence(data.confidence);
        })
        .catch(() => setInsight("⚠️ Could not load insight"));
    };

    load();
    const interval = setInterval(load, 15000);

    return () => clearInterval(interval);

  }, []);

  return (
    <div className="space-y-3">

      <div className="text-sm leading-relaxed">
        💡 {insight}
      </div>

      <div className="flex gap-2 flex-wrap">

        {state === "flow_state" && (
          <span className="text-xs px-2 py-1 rounded-full bg-green-500/10 text-green-400">
            🚀 Flow State
          </span>
        )}

        {state === "distracted" && (
          <span className="text-xs px-2 py-1 rounded-full bg-yellow-500/10 text-yellow-400">
            ⚡ Context Switching
          </span>
        )}

        {state === "idle" && (
          <span className="text-xs px-2 py-1 rounded-full bg-blue-500/10 text-blue-400">
            💤 Low Activity
          </span>
        )}

        <span className="text-xs px-2 py-1 rounded-full bg-primary/10 text-primary">
          🧠 Confidence {Math.round(confidence * 100)}%
        </span>

      </div>

    </div>
  );
};

export default InsightPanel;