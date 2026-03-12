import { useState, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Activity, Minimize2, LayoutGrid, X, GripHorizontal, BarChart3, ListTodo, Brain, Timer, Monitor, MessageCircle, Sun, Zap, Check, Clock, Cpu, Laptop, LightBulb, Tv, Network, Radar } from "lucide-react";
import ProductivityMeter from "@/components/aureon/ProductivityMeter";
import TodoList from "@/components/aureon/TodoList";
import InsightPanel from "@/components/aureon/InsightPanel";
import FocusTimer from "@/components/aureon/FocusTimer";
import AppUsage from "@/components/aureon/AppUsage";
import MiniChat from "@/components/aureon/MiniChat";
import QuickActions from "@/components/aureon/QuickActions";
import BrightnessControl from "@/components/aureon/BrightnessControl";
import DynamicIsland from "@/components/aureon/DynamicIsland";
import SystemStatus from "@/components/aureon/SystemStatus";
import ClockWidget from "@/components/aureon/ClockWidget"
import CognitiveActivity from "@/components/aureon/CognitiveActivity"
import NeuralTimeLine from "@/components/aureon/NeuralTimeLine"
import ContextSwitch from "@/components/aureon/ContextSwitch"
import CognitiveLoad from "@/components/aureon/CognitiveLoad"
import AttentionRadar from "@/components/aureon/AttentionRadar"

interface WidgetDef {
  id: string;
  label: string;
  icon: React.ElementType;
  content: React.ReactNode;
  defaultPos: { x: number; y: number };
}

let ipcRenderer: any = null;

if (typeof window !== "undefined" && (window as any).require) {
  try {
    ipcRenderer = (window as any).require("electron").ipcRenderer;
  } catch {}
}

const TOP_BAR_HEIGHT = 90;

const WIDGETS: WidgetDef[] = [
  { id: "productivity", label: "Productivity Meter", icon: BarChart3, content: <ProductivityMeter />, defaultPos: { x: 40, y: TOP_BAR_HEIGHT + 10 } },
  { id: "todo", label: "Todo List", icon: ListTodo, content: <TodoList />, defaultPos: { x: 400, y: TOP_BAR_HEIGHT + 10 } },
  { id: "insights", label: "Insight Panel", icon: Brain, content: <InsightPanel />, defaultPos: { x: 40, y: TOP_BAR_HEIGHT + 260 } },
  { id: "focus-timer", label: "Focus Timer", icon: Timer, content: <FocusTimer />, defaultPos: { x: 400, y: TOP_BAR_HEIGHT + 260 } },
  { id: "app-usage", label: "App Usage", icon: Monitor, content: <AppUsage />, defaultPos: { x: 40, y: TOP_BAR_HEIGHT + 520 } },
  { id: "chat", label: "Aureon Chat", icon: MessageCircle, content: <MiniChat />, defaultPos: { x: 400, y: TOP_BAR_HEIGHT + 520 } },
  { id: "brightness", label: "Brightness Control", icon: Sun, content: <BrightnessControl />, defaultPos: { x: 760, y: TOP_BAR_HEIGHT + 10 } },
  { id: "quick-actions", label: "Quick Actions", icon: Zap, content: <QuickActions />, defaultPos: { x: 760, y: TOP_BAR_HEIGHT + 260 } },
  { id: "clock", label: "Clock", icon: Clock, content: <ClockWidget />, defaultPos: { x: 760, y: TOP_BAR_HEIGHT + 520 } },
  { id: "system-status", label: "System Status", icon: Cpu, content: <SystemStatus />,  defaultPos: { x: 1120, y: TOP_BAR_HEIGHT + 10 } },
  {id:"cognitive", label:"Neural Activity", icon:Network, content:<CognitiveActivity/>, defaultPos:{x:1120,y:400} },
  {id: "neural-timeline", label: "Neural TimeLine", icon: Activity, content: <NeuralTimeLine />, defaultPos: {x:1120, y:520}},
  {id: "context-switch", label: "ContextSwitch", icon: Tv, content: <ContextSwitch/>, defaultPos:{x: 1480, y: 10}},
  { id:"cognitive-load", label:"Cognitive Load",  icon:Laptop,  content:<CognitiveLoad/>,  defaultPos:{x:1480,y:260}},
  { id:"attention-radar",  label:"Attention Radar", icon:Radar, content:<AttentionRadar/>, defaultPos:{x:1480,y:520}},
];

const STORAGE_KEY = "aureon-widget-state";

function loadState(): Record<string, { open: boolean; x: number; y: number }> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw);
  } catch {}
  return {};
}

function saveState(state: Record<string, { open: boolean; x: number; y: number }>) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

// Draggable floating widget
function FloatingPanel({ def, onClose, initialPos }: { def: WidgetDef; onClose: () => void; initialPos: { x: number; y: number } }) {
  const [pos, setPos] = useState(initialPos);
  const Icon = def.icon;

  const handleDragStart = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    const startX = e.clientX, startY = e.clientY;
    const startPosX = pos.x, startPosY = pos.y;
    const onMove = (ev: MouseEvent) => {
      setPos({ x: Math.max(0, startPosX + ev.clientX - startX), y: Math.max(0, startPosY + ev.clientY - startY) });
    };
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  }, [pos]);

  // Sync position back to parent on unmount or change
  useEffect(() => {
    return () => {
      // Position is saved via the parent's state
    };
  }, []);

  return (
    <motion.div
      initial={{ scale: 0.85, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      exit={{ scale: 0.85, opacity: 0 }}
      transition={{ type: "spring", stiffness: 400, damping: 25 }}
      style={{ position: "fixed", left: pos.x, top: pos.y, width: 340, zIndex: 30 }}
    >
      <div className="glass-panel interactive rounded-xl overflow-hidden shadow-2xl bg-black/2 backdrop-blur-xl border border-white/2 pointer-events-auto">
        <div
          onMouseDown={handleDragStart}
          className="flex items-center justify-between px-4 py-2.5 border-b border-border/40 cursor-grab active:cursor-grabbing select-none"
        >
          <div className="flex items-center gap-2">
            <GripHorizontal className="w-4 h-4 text-muted-foreground/40" />
            <Icon className="w-4 h-4 text-primary" />
            <h3 className="text-sm font-semibold tracking-wide text-foreground/90">{def.label}</h3>
          </div>
          <button
            onMouseDown={(e) => e.stopPropagation()}
            onClick={onClose}
            className="p-1 rounded-md hover:bg-destructive/15 transition-colors group"
          >
            <X className="w-3.5 h-3.5 text-muted-foreground group-hover:text-destructive transition-colors" />
          </button>
        </div>
        <div className="p-4">{def.content}</div>
      </div>
    </motion.div>
  );
}

const Index = () => {
  const [expanded, setExpanded] = useState(true);
  const [isFocused, setIsFocused] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);
  const [openIds, setOpenIds] = useState<Set<string>>(() => {
    const saved = loadState();
    return new Set(Object.entries(saved).filter(([, v]) => v.open).map(([k]) => k));
  });
  const [positions, setPositions] = useState<Record<string, { x: number; y: number }>>(() => {
    const saved = loadState();
    const pos: Record<string, { x: number; y: number }> = {};
    for (const w of WIDGETS) {
      pos[w.id] = saved[w.id] ? { x: saved[w.id].x, y: saved[w.id].y } : w.defaultPos;
    }
    return pos;
  });

  // Save state on changes
  useEffect(() => {
    const state: Record<string, { open: boolean; x: number; y: number }> = {};
    for (const w of WIDGETS) {
      state[w.id] = { open: openIds.has(w.id), x: positions[w.id]?.x ?? w.defaultPos.x, y: positions[w.id]?.y ?? w.defaultPos.y };
    }
    saveState(state);
  }, [openIds, positions]);

  // Focus toggle simulation
  useEffect(() => {
    const interval = setInterval(() => setIsFocused((f) => !f), 15000);
    return () => clearInterval(interval);
  }, []);

  // Ctrl+G hotkey
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === "g" && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        setExpanded((v) => !v);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  // Enable interaction when hovering UI
  // Enable interaction when hovering UI
  useEffect(() => {
    const handleMove = (e: MouseEvent) => {
      if (!ipcRenderer) return;

      const target = e.target as HTMLElement;
      const interactive = target.closest(".interactive");

      ipcRenderer.send("set-ignore-mouse", !interactive);
    };

    window.addEventListener("mousemove", handleMove);

    return () => window.removeEventListener("mousemove", handleMove);
  }, []);

  const toggleWidget = (id: string) => {
    setOpenIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  return (
    <div className="min-h-screen bg-transparent relative pointer-events-none">
      {/* Ambient background */}
      <div className="fixed inset-0 pointer-events-none">
        <div
          className="absolute top-[-20%] left-[-10%] w-[600px] h-[600px] rounded-full opacity-[0.03]"
          style={{ background: "radial-gradient(circle, hsl(var(--primary)), transparent 70%)" }}
        />
        <div
          className="absolute bottom-[-20%] right-[-10%] w-[500px] h-[500px] rounded-full opacity-[0.03]"
          style={{ background: "radial-gradient(circle, hsl(var(--accent)), transparent 70%)" }}
        />
      </div>

      <AnimatePresence mode="wait">
        {expanded ? (
          <>
            {/* TopBar */}
            <motion.div
              key="topbar"
              initial={{ y: -20, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              exit={{ y: -20, opacity: 0 }}
              className="glass-panel interactive rounded-xl px-5 py-2 flex items-center justify-between relative bg-black/70 backdrop-blur-xl border border-white/10 pointer-events-auto"
            >
              {/* Draggable area */}
              <div
                className="flex items-center gap-3"
                style={{ WebkitAppRegion: "drag" }}
              >
                <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center glow-border">
                  <Activity className="w-4 h-4 text-primary" />
                </div>
                <h1 className="text-lg font-bold tracking-widest text-gradient-primary">
                  AUREON
                </h1>
              </div>

              {/* Controls */}
              <div className="flex items-center gap-4">

                {/* Focus Indicator */}
                <motion.div
                  className="flex items-center gap-2 px-3 py-1.5 rounded-full interactive"
                  style={{
                    backgroundColor: isFocused
                      ? "hsl(var(--success)/0.15)"
                      : "hsl(var(--warning)/0.15)",
                    WebkitAppRegion: "no-drag"
                  }}
                  animate={{ scale: [1, 1.02, 1] }}
                  transition={{ repeat: Infinity, duration: 2 }}
                >
                  <div
                    className="w-2 h-2 rounded-full animate-pulse-glow"
                    style={{
                      backgroundColor: isFocused
                        ? "hsl(var(--success))"
                        : "hsl(var(--warning))"
                    }}
                  />
                  <span
                    className="text-xs font-semibold tracking-wide"
                    style={{
                      color: isFocused
                        ? "hsl(var(--success))"
                        : "hsl(var(--warning))"
                    }}
                  >
                    {isFocused ? "FOCUSED" : "DISTRACTED"}
                  </span>
                </motion.div>

                {/* Widgets Menu */}
                <div
                  className="relative interactive"
                  style={{ WebkitAppRegion: "no-drag" }}
                >
                  <button
                    onClick={() => setMenuOpen((v) => !v)}
                    className="flex items-center gap-1.5 px-3 py-2 rounded-lg hover:bg-secondary/20 transition-colors text-sm text-muted-foreground hover:text-foreground"
                  >
                    <LayoutGrid className="w-4 h-4" />
                    <span className="hidden sm:inline">Widgets</span>
                  </button>

                  {menuOpen && (
                    <motion.div
                      initial={{ opacity: 0, y: -8, scale: 0.95 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: -8, scale: 0.95 }}
                      className="absolute top-full right-0 mt-2 z-50 glass-panel interactive rounded-xl p-2 min-w-[220px] shadow-2xl"
                    >
                      <div className="px-3 py-2 text-xs font-semibold text-muted-foreground tracking-wider uppercase">
                        Widgets
                      </div>

                      {WIDGETS.map((w) => {
                        const WIcon = w.icon;

                        return (
                          <button
                            key={w.id}
                            onClick={() => toggleWidget(w.id)}
                            className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-primary/10 transition-colors text-left group"
                          >
                            <WIcon className="w-4 h-4 text-primary/70 group-hover:text-primary transition-colors" />

                            <span className="text-sm text-foreground/80 group-hover:text-foreground flex-1">
                              {w.label}
                            </span>

                            {openIds.has(w.id) && (
                              <Check className="w-3.5 h-3.5 text-success" />
                            )}
                          </button>
                        );
                      })}
                    </motion.div>
                  )}
                </div>

                {/* Minimize */}
                <button
                  onClick={() => setExpanded(false)}
                  className="p-2 rounded-lg hover:bg-secondary/20 transition-colors interactive"
                  style={{ WebkitAppRegion: "no-drag" }}
                >
                  <Minimize2 className="w-4 h-4 text-muted-foreground" />
                </button>

              </div>
            </motion.div>

            {/* Floating Widgets */}
            <AnimatePresence>
              {WIDGETS.filter((w) => openIds.has(w.id)).map((w) => (
                <FloatingPanel
                  key={w.id}
                  def={w}
                  initialPos={positions[w.id] || w.defaultPos}
                  onClose={() => toggleWidget(w.id)}
                />
              ))}
            </AnimatePresence>
          </>
        ) : (
          <DynamicIsland key="island" isFocused={isFocused} onClick={() => setExpanded(true)} />
        )}
      </AnimatePresence>
    </div>
  );
};

export default Index;
