import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { Lock, Shield, DollarSign, CalendarDays } from "lucide-react";
import { usePersona } from "@/lib/PersonaContext";
import { MetricCard } from "@/components/MetricCard";
import { ChickenMascot, KampungHouse, CoconutTree, PaddyField } from "@/components/KampungIllustrations";

const API_BASE_URL = import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";

interface DashboardSummary {
  market: {
    locked_price: number;
    safe_range_low: number;
    safe_range_high: number;
    expected_revenue: number;
    next_lock_days: number;
  };
  contracts: {
    total: number;
    active: number;
    draft: number;
    executed: number;
  };
  cooperative: {
    friends_nearby: number;
  };
}

const Dashboard = () => {
  const { activePersona, targetDate } = usePersona();
  const isFarmer = activePersona.role === "farmer";
  const size = isFarmer ? activePersona.flockSize : activePersona.weeklyCapacity;
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isCancelled = false;

    const fetchSummary = async () => {
      setLoading(true);
      try {
        const params = new URLSearchParams({
          persona_name: activePersona.name,
          role: activePersona.role,
          district: activePersona.district,
          capacity_kg: String(size || 0),
        });

        if (targetDate) {
          params.set("target_date", targetDate);
        }

        const res = await fetch(`${API_BASE_URL}/api/dashboard/summary?${params.toString()}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (!isCancelled) {
          setSummary(data);
        }
      } catch (error) {
        console.error("Failed to load dashboard summary", error);
        if (!isCancelled) {
          setSummary(null);
        }
      } finally {
        if (!isCancelled) {
          setLoading(false);
        }
      }
    };

    fetchSummary();

    return () => {
      isCancelled = true;
    };
  }, [activePersona, size, targetDate]);

  const lockedPrice = summary ? `RM ${summary.market.locked_price.toFixed(2)}/kg` : "RM --/kg";
  const safeRange = summary
    ? `RM ${summary.market.safe_range_low.toFixed(2)}-${summary.market.safe_range_high.toFixed(2)}`
    : "RM --.-- to --.--";
  const revenue = summary
    ? summary.market.expected_revenue.toLocaleString("en-MY", { style: "currency", currency: "MYR" })
    : ((size || 0) * 4.2).toLocaleString("en-MY", { style: "currency", currency: "MYR" });
  const nextLockDay = summary ? `${summary.market.next_lock_days} Days` : "-- Days";
  const friendsNearby = summary?.cooperative.friends_nearby ?? 0;
  const activeContracts = summary?.contracts.active ?? 0;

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
        <MetricCard title="My Locked Price" value={lockedPrice} icon={Lock} colorClass="bg-primary/20" delay={0.1} />
        <MetricCard title="Safe Range" value={safeRange} icon={Shield} colorClass="bg-secondary" delay={0.2} />
        <MetricCard title="Expected Revenue" value={revenue} icon={DollarSign} colorClass="bg-accent" delay={0.3} />
        <MetricCard title="Next Lock Day" value={nextLockDay} icon={CalendarDays} colorClass="bg-muted" delay={0.4} />
      </div>

      {loading && (
        <div className="text-sm text-muted-foreground">Refreshing live dashboard metrics...</div>
      )}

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
              <p className="font-bold text-xl">{friendsNearby} farmers nearby</p>
            </div>
          </div>
          <div className="flex items-center gap-3 p-4 rounded-storybook bg-primary/10 border-2 border-foreground/20">
            <span className="text-3xl">📋</span>
            <div>
              <p className="font-handwriting text-lg">Active Contracts</p>
              <p className="font-bold text-xl">{activeContracts} contracts</p>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default Dashboard;
