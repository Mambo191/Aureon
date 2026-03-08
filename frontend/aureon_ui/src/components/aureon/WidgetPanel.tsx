import { motion } from "framer-motion";
import { ReactNode } from "react";
import { GripVertical } from "lucide-react";

interface WidgetPanelProps {
  title: string;
  icon: ReactNode;
  children: ReactNode;
  delay?: number;
}

const WidgetPanel = ({ title, icon, children, delay = 0 }: WidgetPanelProps) => {
  return (
    <motion.div
      initial={{ scale: 0.9, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      exit={{ scale: 0.9, opacity: 0 }}
      transition={{ delay, type: "spring", stiffness: 300, damping: 25 }}
      className="glass-panel-hover rounded-xl overflow-hidden"
    >
      <div className="flex items-center justify-between px-4 py-3 border-b border-border/40">
        <div className="flex items-center gap-2">
          <span className="text-primary">{icon}</span>
          <h3 className="text-sm font-semibold tracking-wide text-foreground/90">{title}</h3>
        </div>
        <GripVertical className="w-4 h-4 text-muted-foreground/40 cursor-grab" />
      </div>
      <div className="p-4">{children}</div>
    </motion.div>
  );
};

export default WidgetPanel;
