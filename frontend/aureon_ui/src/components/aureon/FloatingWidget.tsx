import { ReactNode, useState, useRef, useCallback } from "react";
import { motion } from "framer-motion";
import { X, GripHorizontal } from "lucide-react";

interface FloatingWidgetProps {
  id: string;
  title: string;
  icon: ReactNode;
  position: { x: number; y: number };
  size: { width: number; height: number };
  onClose: () => void;
  onDragStop: (position: { x: number; y: number }) => void;
  onResize?: (size: { width: number; height: number }) => void;
  children: ReactNode;
}

const FloatingWidget = ({
  title,
  icon,
  position,
  size,
  onClose,
  onDragStop,
  onResize,
  children,
}: FloatingWidgetProps) => {
  const [pos, setPos] = useState(position);
  const [currentSize, setCurrentSize] = useState(size);
  const dragRef = useRef<{ startX: number; startY: number; startPosX: number; startPosY: number } | null>(null);

  const handleDragStart = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    dragRef.current = { startX: e.clientX, startY: e.clientY, startPosX: pos.x, startPosY: pos.y };

    const onMouseMove = (ev: MouseEvent) => {
      if (!dragRef.current) return;
      const newX = dragRef.current.startPosX + ev.clientX - dragRef.current.startX;
      const newY = dragRef.current.startPosY + ev.clientY - dragRef.current.startY;
      setPos({ x: Math.max(0, newX), y: Math.max(0, newY) });
    };

    const onMouseUp = () => {
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("mouseup", onMouseUp);
      setPos((p) => {
        onDragStop(p);
        return p;
      });
      dragRef.current = null;
    };

    window.addEventListener("mousemove", onMouseMove);
    window.addEventListener("mouseup", onMouseUp);
  }, [pos, onDragStop]);

  const handleResizeStart = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const startX = e.clientX;
    const startY = e.clientY;
    const startW = currentSize.width;
    const startH = currentSize.height;

    const onMouseMove = (ev: MouseEvent) => {
      const newW = Math.max(280, startW + ev.clientX - startX);
      const newH = Math.max(150, startH + ev.clientY - startY);
      setCurrentSize({ width: newW, height: newH });
    };

    const onMouseUp = () => {
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("mouseup", onMouseUp);
      setCurrentSize((s) => {
        onResize?.(s);
        return s;
      });
    };

    window.addEventListener("mousemove", onMouseMove);
    window.addEventListener("mouseup", onMouseUp);
  }, [currentSize, onResize]);

  return (
    <motion.div
      initial={{ scale: 0.85, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ type: "spring", stiffness: 400, damping: 25 }}
      className="absolute z-20"
      style={{
        left: pos.x,
        top: pos.y,
        width: currentSize.width,
      }}
    >
      <div
        className="glass-panel rounded-xl overflow-hidden shadow-2xl"
        style={{ minHeight: currentSize.height }}
      >
        {/* Title bar - drag handle */}
        <div
          onMouseDown={handleDragStart}
          className="flex items-center justify-between px-4 py-2.5 border-b border-border/40 cursor-grab active:cursor-grabbing select-none"
        >
          <div className="flex items-center gap-2">
            <GripHorizontal className="w-4 h-4 text-muted-foreground/40" />
            <span className="text-primary">{icon}</span>
            <h3 className="text-sm font-semibold tracking-wide text-foreground/90">{title}</h3>
          </div>
          <button
            onMouseDown={(e) => e.stopPropagation()}
            onClick={onClose}
            className="p-1 rounded-md hover:bg-destructive/15 transition-colors group"
          >
            <X className="w-3.5 h-3.5 text-muted-foreground group-hover:text-destructive transition-colors" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4">{children}</div>

        {/* Resize handle */}
        <div
          onMouseDown={handleResizeStart}
          className="absolute bottom-0 right-0 w-4 h-4 cursor-se-resize opacity-30 hover:opacity-70 transition-opacity"
          style={{
            background: "linear-gradient(135deg, transparent 50%, hsl(var(--muted-foreground)) 50%)",
            borderRadius: "0 0 0.75rem 0",
          }}
        />
      </div>
    </motion.div>
  );
};

export default FloatingWidget;
