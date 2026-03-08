import { useState } from "react";
import { motion } from "framer-motion";
import { Sun, SunDim } from "lucide-react";

const BrightnessControl = () => {
  const [brightness, setBrightness] = useState(100);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <SunDim className="w-4 h-4 text-muted-foreground" />
        </div>
        <span className="text-2xl font-bold font-mono text-gradient-primary">{brightness}%</span>
        <div className="flex items-center gap-2">
          <Sun className="w-4 h-4 text-primary" />
        </div>
      </div>

      <div className="relative">
        <div className="h-3 bg-secondary rounded-full overflow-hidden">
          <motion.div
            className="h-full rounded-full"
            style={{
              background: "linear-gradient(90deg, hsl(var(--muted-foreground)), hsl(var(--primary)), hsl(var(--warning)))",
            }}
            animate={{ width: `${brightness}%` }}
            transition={{ duration: 0.15 }}
          />
        </div>
        <input
          type="range"
          min="0"
          max="100"
          value={brightness}
          onChange={(e) => setBrightness(Number(e.target.value))}
          className="absolute inset-0 w-full opacity-0 cursor-pointer"
        />
      </div>

      <div className="flex justify-between text-xs text-muted-foreground">
        <span>Dimmed</span>
        <span>Full Brightness</span>
      </div>

      {/* Visual brightness preview */}
      <div
        className="h-12 rounded-lg border border-border/40 transition-all duration-200 flex items-center justify-center"
        style={{
          backgroundColor: `hsl(var(--card) / ${brightness / 100})`,
          boxShadow: brightness > 50
            ? `0 0 ${brightness / 3}px hsl(var(--primary) / ${brightness / 400})`
            : "none",
        }}
      >
        <span className="text-xs text-muted-foreground">Preview</span>
      </div>
    </div>
  );
};

export default BrightnessControl;
