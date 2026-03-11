import { useState } from "react";
import { motion } from "framer-motion";
import { Activity, Minimize2, LayoutGrid, ChevronsDown } from "lucide-react";
import WidgetMenu from "./WidgetMenu";
import type { WidgetState } from "@/hooks/useWidgetManager";

interface TopBarProps {
  isFocused: boolean;
  widgets: WidgetState[];
  onToggleWidget: (id: string) => void;
  onMinimize: () => void;
}

const TopBar = ({ isFocused, widgets, onToggleWidget, onMinimize }: TopBarProps) => {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <motion.div
      initial={{ y: -20, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      className="glass-panel rounded-xl px-5 py-3 flex items-center justify-between relative"
    >
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center glow-border">
          <Activity className="w-4 h-4 text-primary" />
        </div>
        <h1 className="text-lg font-bold tracking-widest text-gradient-primary">AUREON</h1>
      </div>

      <div className="flex items-center gap-4">
        <motion.div
          className="flex items-center gap-2 px-3 py-1.5 rounded-full"
          style={{
            backgroundColor: isFocused
              ? "hsl(var(--success) / 0.15)"
              : "hsl(var(--warning) / 0.15)",
          }}
          animate={{ scale: [1, 1.02, 1] }}
          transition={{ repeat: Infinity, duration: 2 }}
        >
          <div
            className="w-2 h-2 rounded-full animate-pulse-glow"
            style={{
              backgroundColor: isFocused
                ? "hsl(var(--success))"
                : "hsl(var(--warning))",
            }}
          />
          <span
            className="text-xs font-semibold tracking-wide"
            style={{
              color: isFocused
                ? "hsl(var(--success))"
                : "hsl(var(--warning))",
            }}
          >
            {isFocused ? "FOCUSED" : "DISTRACTED"}
          </span>
        </motion.div>

        <div className="relative">
          <button
            onClick={() => setMenuOpen(!menuOpen)}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg hover:bg-secondary transition-colors text-sm text-muted-foreground hover:text-foreground"
          >
            <LayoutGrid className="w-4 h-4" />
            <span className="hidden sm:inline">Widgets</span>
          </button>
          <WidgetMenu
            isOpen={menuOpen}
            widgets={widgets}
            onToggle={(id) => {
              onToggleWidget(id);
            }}
            onClose={() => setMenuOpen(false)}
          />
        </div>

        <button
          onClick={onMinimize}
          className="p-2 rounded-lg hover:bg-secondary transition-colors"
        >
          <Minimize2 className="w-4 h-4 text-muted-foreground" />
        </button>
      </div>
    </motion.div>
  );
};

export default TopBar;
