import { motion } from "framer-motion";

const ProductivityMeter = () => {
  const focusPercent = 72;

  return (
    <div className="space-y-4">
      <div className="flex items-end justify-between">
        <span className="text-4xl font-bold text-gradient-primary font-mono">{focusPercent}%</span>
        <span className="text-xs text-muted-foreground">Focus Rate</span>
      </div>
      <div className="h-3 bg-secondary rounded-full overflow-hidden">
        <motion.div
          className="h-full rounded-full"
          style={{ background: "linear-gradient(90deg, hsl(var(--primary)), hsl(var(--accent)))" }}
          initial={{ width: 0 }}
          animate={{ width: `${focusPercent}%` }}
          transition={{ delay: 0.2, duration: 1, ease: "easeOut" }}
        />
      </div>
      <div className="flex justify-between text-xs text-muted-foreground">
        <span>4.3h focused</span>
        <span>1.7h distracted</span>
      </div>
    </div>
  );
};

export default ProductivityMeter;
