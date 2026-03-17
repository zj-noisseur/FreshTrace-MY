import { motion } from "framer-motion";
import { Lock, Shield, DollarSign, CalendarDays } from "lucide-react";
import { usePersona } from "@/lib/PersonaContext";
import { MetricCard } from "@/components/MetricCard";
import { ChickenMascot, KampungHouse, CoconutTree, PaddyField } from "@/components/KampungIllustrations";

const Dashboard = () => {
  const { activePersona } = usePersona();
  const isFarmer = activePersona.role === "farmer";
  const size = isFarmer ? activePersona.flockSize : activePersona.weeklyCapacity;
  const revenue = ((size || 10000) * 4.2).toLocaleString("en-MY", { style: "currency", currency: "MYR" });

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Hero Welcome */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6 md:p-8 overflow-hidden"
      >
        {/* Background illustrations */}
        <div className="absolute right-4 bottom-0 opacity-20 pointer-events-none">
          <KampungHouse className="w-40 h-32" />
        </div>
        <div className="absolute right-48 bottom-2 opacity-15 pointer-events-none">
          <CoconutTree className="w-20 h-36" />
        </div>

        <div className="relative z-10 flex items-start gap-4">
          <motion.div
            animate={{ rotate: [0, -5, 5, -5, 0] }}
            transition={{ repeat: Infinity, duration: 4, ease: "easeInOut" }}
          >
            <ChickenMascot className="w-24 h-24 shrink-0" mood="happy" />
          </motion.div>
          <div>
            <h1 className="font-handwriting text-3xl md:text-4xl font-bold tracking-tight">
              Selamat Pagi, {activePersona.name}! ☀️
            </h1>
            <p className="text-lg text-muted-foreground mt-1 leading-relaxed">
              Let's protect our kampung's future together! Looking good today — your chickens are happy! 🐔
            </p>
            <div className="flex items-center gap-2 mt-2">
              <span className="text-3xl">{activePersona.avatar}</span>
              <span className="px-3 py-1 rounded-full border-2 border-foreground bg-secondary text-sm font-semibold capitalize">
                {activePersona.role} · {activePersona.district}
              </span>
            </div>
          </div>
        </div>
        <PaddyField className="w-full h-8 mt-4 opacity-60" />
      </motion.div>

      {/* Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="My Locked Price" value="RM 4.20/kg" icon={Lock} colorClass="bg-primary/20" delay={0.1} />
        <MetricCard title="Safe Range" value="RM 3.80–4.60" icon={Shield} colorClass="bg-secondary" delay={0.2} />
        <MetricCard title="Expected Revenue" value={revenue} icon={DollarSign} colorClass="bg-accent" delay={0.3} />
        <MetricCard title="Next Lock Day" value="3 Days" icon={CalendarDays} colorClass="bg-muted" delay={0.4} />
      </div>

      {/* Quick summary */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.5 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <h2 className="font-handwriting text-2xl font-bold mb-3">Your Kampung at a Glance 🏘️</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="flex items-center gap-3 p-4 rounded-storybook bg-secondary/50 border-2 border-foreground/20">
            <span className="text-3xl">🐔</span>
            <div>
              <p className="font-handwriting text-lg">{isFarmer ? "Flock Size" : "Weekly Capacity"}</p>
              <p className="font-bold text-xl">{(size || 0).toLocaleString()} kg</p>
            </div>
          </div>
          <div className="flex items-center gap-3 p-4 rounded-storybook bg-accent/30 border-2 border-foreground/20">
            <span className="text-3xl">🤝</span>
            <div>
              <p className="font-handwriting text-lg">Cooperative Friends</p>
              <p className="font-bold text-xl">5 farmers nearby</p>
            </div>
          </div>
          <div className="flex items-center gap-3 p-4 rounded-storybook bg-primary/10 border-2 border-foreground/20">
            <span className="text-3xl">📋</span>
            <div>
              <p className="font-handwriting text-lg">Active Contracts</p>
              <p className="font-bold text-xl">2 contracts</p>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default Dashboard;
