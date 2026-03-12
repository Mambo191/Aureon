import { useState, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
Activity,
Minimize2,
LayoutGrid,
X,
GripHorizontal,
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
Cpu,
Laptop,
Tv,
Network,
Radar
} from "lucide-react";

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
import ClockWidget from "@/components/aureon/ClockWidget";
import CognitiveActivity from "@/components/aureon/CognitiveActivity";
import NeuralTimeLine from "@/components/aureon/NeuralTimeLine";
import ContextSwitch from "@/components/aureon/ContextSwitch";
import CognitiveLoad from "@/components/aureon/CognitiveLoad";
import AttentionRadar from "@/components/aureon/AttentionRadar";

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
{ id: "system-status", label: "System Status", icon: Cpu, content: <SystemStatus />, defaultPos: { x: 1120, y: TOP_BAR_HEIGHT + 10 } },
{ id: "cognitive", label: "Neural Activity", icon: Network, content: <CognitiveActivity />, defaultPos: { x: 1120, y: 400 } },
{ id: "neural-timeline", label: "Neural Timeline", icon: Activity, content: <NeuralTimeLine />, defaultPos: { x: 1120, y: 520 } },
{ id: "context-switch", label: "Context Switch", icon: Tv, content: <ContextSwitch />, defaultPos: { x: 1480, y: 10 } },
{ id: "cognitive-load", label: "Cognitive Load", icon: Laptop, content: <CognitiveLoad />, defaultPos: { x: 1480, y: 260 } },
{ id: "attention-radar", label: "Attention Radar", icon: Radar, content: <AttentionRadar />, defaultPos: { x: 1480, y: 520 } }
];

function FloatingPanel({ def, onClose, initialPos }: { def: WidgetDef; onClose: () => void; initialPos: { x: number; y: number } }) {

const [pos, setPos] = useState(initialPos);
const Icon = def.icon;

const handleDragStart = useCallback((e: React.MouseEvent) => {

e.preventDefault();

const startX = e.clientX;
const startY = e.clientY;

const startPosX = pos.x;
const startPosY = pos.y;

const onMove = (ev: MouseEvent) => {
setPos({
x: Math.max(0, startPosX + ev.clientX - startX),
y: Math.max(0, startPosY + ev.clientY - startY)
});
};

const onUp = () => {
window.removeEventListener("mousemove", onMove);
window.removeEventListener("mouseup", onUp);
};

window.addEventListener("mousemove", onMove);
window.addEventListener("mouseup", onUp);

}, [pos]);

return (

<motion.div
initial={{ scale: 0.85, opacity: 0 }}
animate={{ scale: 1, opacity: 1 }}
exit={{ scale: 0.85, opacity: 0 }}
transition={{ type: "spring", stiffness: 400, damping: 25 }}
style={{ position: "fixed", left: pos.x, top: pos.y, width: 340, zIndex: 30 }}
className="interactive"
>

<div className="glass-panel rounded-xl overflow-hidden shadow-2xl bg-black/30 backdrop-blur-xl border border-white/10 pointer-events-auto">

<div
onMouseDown={handleDragStart}
className="flex items-center justify-between px-4 py-2.5 border-b border-border/40 cursor-grab active:cursor-grabbing select-none"
>

<div className="flex items-center gap-2">
<GripHorizontal className="w-4 h-4 text-muted-foreground/40" />
<Icon className="w-4 h-4 text-primary" />
<h3 className="text-sm font-semibold">{def.label}</h3>
</div>

<button
onMouseDown={(e) => e.stopPropagation()}
onClick={onClose}
className="p-1 rounded-md hover:bg-destructive/15"
>
<X className="w-3.5 h-3.5 text-muted-foreground" />
</button>

</div>

<div className="p-4">
{def.content}
</div>

</div>
</motion.div>
);
}

export default function Index() {

const [expanded, setExpanded] = useState(true);
const [isFocused, setIsFocused] = useState(true);
const [menuOpen, setMenuOpen] = useState(false);
const [openIds, setOpenIds] = useState<Set<string>>(new Set());

useEffect(() => {

const handleMove = (e: MouseEvent) => {

if (!ipcRenderer) return;

const el = document.elementFromPoint(e.clientX, e.clientY) as HTMLElement | null;

const interactive = el?.closest(".interactive");

ipcRenderer.send("set-ignore-mouse", !interactive);

};

window.addEventListener("mousemove", handleMove);

return () => window.removeEventListener("mousemove", handleMove);

}, []);

const toggleWidget = (id: string) => {

setOpenIds(prev => {

const next = new Set(prev);

if (next.has(id)) next.delete(id);
else next.add(id);

return next;

});

};

return (

<div className="min-h-screen bg-transparent relative pointer-events-none">

<AnimatePresence mode="wait">

{expanded ? (

<>

<motion.div
initial={{ y: -20, opacity: 0 }}
animate={{ y: 0, opacity: 1 }}
exit={{ y: -20, opacity: 0 }}
className="glass-panel interactive rounded-xl px-5 py-2 flex items-center justify-between bg-black/70 backdrop-blur-xl border border-white/10 pointer-events-auto"
>

<div className="flex items-center gap-3" style={{ WebkitAppRegion: "drag" }}>
<Activity className="w-4 h-4 text-primary" />
<h1 className="font-bold tracking-widest">AUREON</h1>
</div>

<div className="flex items-center gap-4">

<div className="relative interactive" style={{ WebkitAppRegion: "no-drag" }}>

<button
onClick={() => setMenuOpen(v => !v)}
className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-secondary/20"
>

<LayoutGrid className="w-4 h-4"/>
Widgets

</button>

{menuOpen && (

<motion.div
initial={{ opacity: 0, y: -8 }}
animate={{ opacity: 1, y: 0 }}
className="absolute right-0 mt-2 glass-panel rounded-xl p-2 w-[220px] interactive"
>

{WIDGETS.map(w => {

const Icon = w.icon;

return (

<button
key={w.id}
onClick={() => toggleWidget(w.id)}
className="flex items-center gap-3 w-full px-3 py-2 hover:bg-primary/10 rounded-lg"
>

<Icon className="w-4 h-4"/>
<span className="flex-1 text-left">{w.label}</span>

{openIds.has(w.id) && <Check className="w-4 h-4 text-green-400"/>}

</button>

);

})}

</motion.div>

)}

</div>

<button
onClick={() => setExpanded(false)}
className="p-2 rounded-lg hover:bg-secondary/20 interactive"
style={{ WebkitAppRegion: "no-drag" }}
>

<Minimize2 className="w-4 h-4"/>

</button>

</div>

</motion.div>

<AnimatePresence>

{WIDGETS.filter(w => openIds.has(w.id)).map(w => (

<FloatingPanel
key={w.id}
def={w}
initialPos={w.defaultPos}
onClose={() => toggleWidget(w.id)}
/>

))}

</AnimatePresence>

</>

) : (

<div
className="interactive"
style={{ WebkitAppRegion: "drag", pointerEvents: "auto" }}
>

<DynamicIsland
isFocused={isFocused}
onClick={() => setExpanded(true)}
/>

</div>

)}

</AnimatePresence>

</div>

);

}