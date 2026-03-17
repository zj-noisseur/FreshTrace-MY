import { motion } from "framer-motion";
import { LucideIcon } from "lucide-react";

interface MetricCardProps {
  title: string;
  value: string;
  icon: LucideIcon;
  colorClass: string;
  delay?: number;
}

export const MetricCard: React.FC<MetricCardProps> = ({ title, value, icon: Icon, colorClass, delay = 0 }) => (
  <motion.div
    initial={{ opacity: 0, y: 20, scale: 0.9 }}
    animate={{ opacity: 1, y: 0, scale: 1 }}
    transition={{ delay, duration: 0.4, type: "spring", bounce: 0.4 }}
    className="p-5 rounded-storybook border-2 border-foreground bg-card shadow-sticker hover:shadow-sticker-hover transition-shadow flex items-center gap-4"
  >
    <div className={`p-3 rounded-full border-2 border-foreground ${colorClass}`}>
      <Icon className="w-7 h-7 text-foreground" />
    </div>
    <div>
      <p className="font-handwriting text-lg text-muted-foreground">{title}</p>
      <h3 className="text-2xl font-bold text-foreground">{value}</h3>
    </div>
  </motion.div>
);
