import { motion } from "framer-motion";
import { Activity } from "lucide-react";

interface DynamicIslandProps {
  isFocused: boolean;
  onClick: () => void;
}

const DynamicIsland = ({ isFocused, onClick }: DynamicIslandProps) => {
  return (
    <motion.button
      onClick={onClick}
      initial={{ scale: 0, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      exit={{ scale: 0, opacity: 0 }}
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      className="fixed bottom-6 right-6 glass-panel glow-border rounded-2xl px-5 py-3 flex items-center gap-3 cursor-pointer z-50"
    >
      <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center">
        <Activity className="w-4 h-4 text-primary" />
      </div>
      <div className="text-left">
        <div className="text-xs font-bold tracking-wider text-gradient-primary">AUREON</div>
        <div
          className="text-[10px] font-medium"
          style={{ color: isFocused ? "hsl(var(--success))" : "hsl(var(--warning))" }}
        >
          {isFocused ? "Focused • 72%" : "Distracted • Check in"}
        </div>
      </div>
    </motion.button>
  );
};

export default DynamicIsland;
