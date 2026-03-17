import { motion } from "framer-motion";
import { usePersona } from "@/lib/PersonaContext";
import { MetricCard } from "@/components/MetricCard";
import { ChickenMascot, SmallTruck } from "@/components/KampungIllustrations";
import { Lock, Shield, TrendingUp, CalendarDays, Users } from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Line } from "recharts";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";

const forecastData = [
  { week: "W1", price: 4.20, low: 3.95, high: 4.45 },
  { week: "W2", price: 4.18, low: 3.88, high: 4.48 },
  { week: "W3", price: 4.25, low: 3.92, high: 4.55 },
  { week: "W4", price: 4.30, low: 3.98, high: 4.60 },
  { week: "W5", price: 4.22, low: 3.90, high: 4.50 },
  { week: "W6", price: 4.28, low: 3.95, high: 4.58 },
  { week: "W7", price: 4.35, low: 4.00, high: 4.65 },
  { week: "W8", price: 4.32, low: 3.98, high: 4.62 },
];

const ContractBuilder = () => {
  const { activePersona } = usePersona();
  const [contractOpen, setContractOpen] = useState(false);
  const isFarmer = activePersona.role === "farmer";
  const size = isFarmer ? activePersona.flockSize : activePersona.weeklyCapacity;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">Contract Builder 📝</h1>
        <p className="text-muted-foreground text-lg mt-1">Lock in your fair price today, {activePersona.name}!</p>
      </motion.div>

      {/* Hero Price */}
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ type: "spring", bounce: 0.4 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-8 text-center relative overflow-hidden"
      >
        <div className="absolute left-4 top-4">
          <ChickenMascot className="w-20 h-20" mood="happy" />
        </div>
        <div className="absolute right-4 bottom-4 opacity-30">
          <SmallTruck className="w-24 h-16" />
        </div>
        <p className="font-handwriting text-xl text-muted-foreground">Your Locked Selling Price</p>
        <motion.h2
          className="font-handwriting text-6xl md:text-7xl font-bold text-primary mt-2"
          animate={{ scale: [1, 1.02, 1] }}
          transition={{ repeat: Infinity, duration: 3 }}
        >
          RM 4.20/kg
        </motion.h2>
        <p className="text-muted-foreground mt-2 font-semibold">
          {activePersona.avatar} {activePersona.name} · {(size || 0).toLocaleString()} kg · {activePersona.district}
        </p>
      </motion.div>

      {/* Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="Lock Price" value="RM 4.20/kg" icon={Lock} colorClass="bg-primary/20" delay={0.1} />
        <MetricCard title="Safe Range" value="RM 3.80–4.60" icon={Shield} colorClass="bg-secondary" delay={0.15} />
        <MetricCard title="Trend" value="+2.4%" icon={TrendingUp} colorClass="bg-accent/40" delay={0.2} />
        <MetricCard title="Lock Period" value="8 Weeks" icon={CalendarDays} colorClass="bg-muted" delay={0.25} />
      </div>

      {/* Fan Chart */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <h2 className="font-handwriting text-2xl font-bold mb-4">Your Chicken Price Story (Next 8 Weeks) 📈</h2>
        <ResponsiveContainer width="100%" height={250}>
          <AreaChart data={forecastData}>
            <CartesianGrid strokeDasharray="5 5" stroke="#E8E0D0" />
            <XAxis dataKey="week" tick={{ fontFamily: "Quicksand", fontWeight: 600 }} />
            <YAxis domain={[3.5, 5]} tick={{ fontFamily: "Quicksand", fontWeight: 600 }} tickFormatter={(v) => `RM${v}`} />
            <Tooltip contentStyle={{ borderRadius: "1.5rem", border: "2px solid #2D3436", fontFamily: "Quicksand" }} />
            <Area type="monotone" dataKey="high" stroke="none" fill="#D1FAE5" fillOpacity={0.8} />
            <Area type="monotone" dataKey="low" stroke="none" fill="#FFFBEB" fillOpacity={1} />
            <Line type="monotone" dataKey="price" stroke="#FB923C" strokeWidth={3} dot={{ r: 5, fill: "#FB923C", stroke: "#2D3436", strokeWidth: 2 }} />
          </AreaChart>
        </ResponsiveContainer>
      </motion.div>

      {/* Cooperative */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="rounded-storybook border-2 border-foreground bg-secondary/30 shadow-sticker p-6"
      >
        <div className="flex items-center gap-3 mb-2">
          <Users className="w-6 h-6" />
          <h2 className="font-handwriting text-2xl font-bold">Join Your Kampung Friends! 🤝</h2>
        </div>
        <p className="text-muted-foreground mb-3">5 farmers within 15km — total 44,500 kg pooled together for better bargaining power!</p>
        <div className="flex flex-wrap gap-2">
          {["Ahmad Poultry", "Hassan Enterprise", "Leelim Poultry", "Mohd Firdaus"].map((n) => (
            <span key={n} className="px-3 py-1 rounded-full border-2 border-foreground/30 bg-card text-sm font-semibold">
              🧑‍🌾 {n}
            </span>
          ))}
        </div>
      </motion.div>

      {/* CTA */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="text-center"
      >
        <motion.div whileTap={{ scale: 0.95 }}>
          <Button
            onClick={() => setContractOpen(true)}
            className="rounded-storybook text-xl font-handwriting px-10 py-7 shadow-sticker hover:shadow-sticker-hover"
            size="lg"
          >
            Generate My Storybook Contract 📜
          </Button>
        </motion.div>
      </motion.div>

      {/* Contract Dialog */}
      <Dialog open={contractOpen} onOpenChange={setContractOpen}>
        <DialogContent className="max-w-2xl rounded-storybook border-2 border-foreground bg-[#FFF8E7] shadow-sticker max-h-[90vh] overflow-y-auto">
          <DialogTitle className="font-handwriting text-3xl text-center">📜 Forward Contract</DialogTitle>
          <div className="space-y-4 p-2">
            <div className="text-center">
              <ChickenMascot className="w-16 h-16 mx-auto" mood="happy" />
              <p className="font-handwriting text-xl mt-2">Kampung Heroes Forward Contract</p>
            </div>

            <div className="border-2 border-foreground/30 rounded-storybook p-4 bg-card">
              <h3 className="font-handwriting text-xl font-bold mb-2">Contract Details</h3>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <p><strong>Seller:</strong> {activePersona.name}</p>
                <p><strong>Role:</strong> {activePersona.role}</p>
                <p><strong>District:</strong> {activePersona.district}</p>
                <p><strong>Quantity:</strong> {(size || 0).toLocaleString()} kg</p>
                <p><strong>Lock Price:</strong> RM 4.20/kg</p>
                <p><strong>Period:</strong> 8 weeks</p>
                <p><strong>Total Value:</strong> RM {((size || 0) * 4.2).toLocaleString()}</p>
                <p><strong>Date:</strong> {new Date().toLocaleDateString("en-MY")}</p>
              </div>
            </div>

            <div className="border-2 border-foreground/30 rounded-storybook p-4 bg-card">
              <h3 className="font-handwriting text-xl font-bold mb-2">Terms & Conditions 🤝</h3>
              <ul className="text-sm space-y-1 list-disc list-inside text-muted-foreground">
                <li>Price locked at RM 4.20/kg for 8 weeks</li>
                <li>Delivery to Ipoh collection point weekly</li>
                <li>Quality standards: Grade A broiler, 1.5–2.5 kg</li>
                <li>Payment within 3 business days of delivery</li>
              </ul>
            </div>

            <motion.div
              initial={{ scale: 0, rotate: -30 }}
              animate={{ scale: 1, rotate: 0 }}
              transition={{ type: "spring", bounce: 0.5, delay: 0.3 }}
              className="text-center py-4"
            >
              <div className="inline-block px-8 py-3 border-4 border-destructive rounded-storybook transform -rotate-6">
                <p className="font-handwriting text-2xl font-bold text-destructive">KAMPUNG APPROVED ✅</p>
              </div>
            </motion.div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ContractBuilder;
