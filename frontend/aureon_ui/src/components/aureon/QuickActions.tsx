import { CheckCircle2, Target, Coffee, Volume2 } from "lucide-react";
import { toast } from "sonner";

const actions = [
  { label: "Start Focus", icon: Target, action: () => toast.success("Focus session started!") },
  { label: "Mark Done", icon: CheckCircle2, action: () => toast.success("Latest task marked done!") },
  { label: "Take Break", icon: Coffee, action: () => toast.info("Break started — 5 min") },
  { label: "Mute Alerts", icon: Volume2, action: () => toast("Alerts muted for 30 min") },
];

const QuickActions = () => {
  return (
    <div className="grid grid-cols-2 gap-2">
      {actions.map((a) => (
        <button
          key={a.label}
          onClick={a.action}
          className="flex items-center gap-2 px-3 py-2.5 rounded-lg bg-secondary/60 hover:bg-primary/15 hover:text-primary text-sm text-foreground/70 transition-all duration-200 group"
        >
          <a.icon className="w-4 h-4 group-hover:scale-110 transition-transform" />
          {a.label}
        </button>
      ))}
    </div>
  );
};

export default QuickActions;
