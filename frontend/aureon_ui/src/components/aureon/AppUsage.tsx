import { motion } from "framer-motion";

const apps = [
  { name: "VS Code", time: "2h 14m", percent: 45, color: "hsl(var(--primary))" },
  { name: "Chrome", time: "1h 32m", percent: 31, color: "hsl(var(--accent))" },
  { name: "Slack", time: "48m", percent: 16, color: "hsl(var(--warning))" },
];

const AppUsage = () => {
  return (
    <div className="space-y-3">
      {apps.map((app, i) => (
        <div key={app.name} className="space-y-1">
          <div className="flex justify-between text-sm">
            <span className="text-foreground/80">{app.name}</span>
            <span className="text-muted-foreground font-mono text-xs">{app.time}</span>
          </div>
          <div className="h-2 bg-secondary rounded-full overflow-hidden">
            <motion.div
              className="h-full rounded-full"
              style={{ backgroundColor: app.color }}
              initial={{ width: 0 }}
              animate={{ width: `${app.percent}%` }}
              transition={{ delay: 0.2 + i * 0.1, duration: 0.8, ease: "easeOut" }}
            />
          </div>
        </div>
      ))}
    </div>
  );
};

export default AppUsage;
