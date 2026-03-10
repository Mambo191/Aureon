import { createPortal } from "react-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  BarChart3,
  ListTodo,
  Brain,
  Timer,
  Monitor,
  MessageCircle,
  Sun,
  Zap,
  Check,
  Clock,
  Cpu
} from "lucide-react";
import type { WidgetState } from "@/hooks/useWidgetManager";

const WIDGET_ICONS: Record<string, React.ElementType> = {
  productivity: BarChart3,
  todo: ListTodo,
  insights: Brain,
  "focus-timer": Timer,
  "app-usage": Monitor,
  chat: MessageCircle,
  brightness: Sun,
  "quick-actions": Zap,
  clock: Clock,
  "system-status": Cpu,
};

interface WidgetMenuProps {
  isOpen: boolean;
  widgets: WidgetState[];
  onToggle: (id: string) => void;
  onClose: () => void;
}

const WidgetMenu = ({ isOpen, widgets, onToggle, onClose }: WidgetMenuProps) => {
  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Portal backdrop to escape transform containing block */}
          {createPortal(
            <div
              className="fixed inset-0 z-40"
              onClick={onClose}
              style={{ cursor: "default" }}
            />,
            document.body
          )}
          <motion.div
            initial={{ opacity: 0, y: -8, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 0.95 }}
            transition={{ duration: 0.15 }}
            className="absolute top-full right-0 mt-2 z-50 glass-panel rounded-xl p-2 min-w-[220px] shadow-2xl"
          >
            <div className="px-3 py-2 text-xs font-semibold text-muted-foreground tracking-wider uppercase">
              Widgets
            </div>
            {widgets.map((w) => {
              const Icon = WIDGET_ICONS[w.id] || BarChart3;
              return (
                <button
                  key={w.id}
                  onClick={() => onToggle(w.id)}
                  className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-primary/10 transition-colors text-left group"
                >
                  <Icon className="w-4 h-4 text-primary/70 group-hover:text-primary transition-colors" />
                  <span className="text-sm text-foreground/80 group-hover:text-foreground flex-1">
                    {w.label}
                  </span>
                  {w.isOpen && (
                    <Check className="w-3.5 h-3.5 text-success" />
                  )}
                </button>
              );
            })}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
};

export default WidgetMenu;
