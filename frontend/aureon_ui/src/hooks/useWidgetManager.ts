import { useState, useEffect, useCallback } from "react";

export interface WidgetState {
  id: string;
  label: string;
  isOpen: boolean;
  position: { x: number; y: number };
  size: { width: number; height: number };
}

export type WidgetId =
  | "productivity"
  | "todo"
  | "insights"
  | "focus-timer"
  | "app-usage"
  | "chat"
  | "brightness"
  | "quick-actions"
  | "clock"
  | "system-status";

const DEFAULT_WIDGETS: WidgetState[] = [
  { id: "productivity", label: "Productivity Meter", isOpen: false, position: { x: 60, y: 80 }, size: { width: 340, height: 200 } },
  { id: "todo", label: "Todo List", isOpen: false, position: { x: 420, y: 80 }, size: { width: 340, height: 320 } },
  { id: "insights", label: "Insight Panel", isOpen: false, position: { x: 780, y: 80 }, size: { width: 340, height: 200 } },
  { id: "focus-timer", label: "Focus Timer", isOpen: false, position: { x: 60, y: 340 }, size: { width: 340, height: 320 } },
  { id: "app-usage", label: "App Usage", isOpen: false, position: { x: 420, y: 420 }, size: { width: 340, height: 220 } },
  { id: "chat", label: "Aureon Chat", isOpen: false, position: { x: 780, y: 500 }, size: { width: 340, height: 320 } },
  { id: "brightness", label: "Brightness Control", isOpen: false, position: { x: 60, y: 680 }, size: { width: 340, height: 180 } },
  { id: "quick-actions", label: "Quick Actions", isOpen: false, position: { x: 420, y: 660 }, size: { width: 340, height: 200 } },
  { id: "clock", label: "Clock", isOpen: false, position: { x: 60, y: 420}, size: {width: 340, height: 200}},
  { id: "system-status", label: "System Status", isOpen: false, position: { x: 780, y: 520 }, size: { width: 320, height: 180 } }
];

const STORAGE_KEY = "aureon-widgets";

function loadWidgets(): WidgetState[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw);
  } catch {}
  return DEFAULT_WIDGETS;
}

function saveWidgets(widgets: WidgetState[]) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(widgets));
}

export function useWidgetManager() {
  const [widgets, setWidgets] = useState<WidgetState[]>(loadWidgets);

  useEffect(() => {
    saveWidgets(widgets);
  }, [widgets]);

  const toggleWidget = useCallback((id: string) => {
    setWidgets((prev) =>
      prev.map((w) => (w.id === id ? { ...w, isOpen: !w.isOpen } : w))
    );
  }, []);

  const openWidget = useCallback((id: string) => {
    setWidgets((prev) =>
      prev.map((w) => (w.id === id ? { ...w, isOpen: true } : w))
    );
  }, []);

  const closeWidget = useCallback((id: string) => {
    setWidgets((prev) =>
      prev.map((w) => (w.id === id ? { ...w, isOpen: false } : w))
    );
  }, []);

  const updatePosition = useCallback((id: string, position: { x: number; y: number }) => {
    setWidgets((prev) =>
      prev.map((w) => (w.id === id ? { ...w, position } : w))
    );
  }, []);

  const updateSize = useCallback((id: string, size: { width: number; height: number }) => {
    setWidgets((prev) =>
      prev.map((w) => (w.id === id ? { ...w, size } : w))
    );
  }, []);

  const openWidgets = widgets.filter((w) => w.isOpen);

  return { widgets, openWidgets, toggleWidget, openWidget, closeWidget, updatePosition, updateSize };
}
