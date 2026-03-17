import { motion } from "framer-motion";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from "recharts";
import { ChickenMascot } from "@/components/KampungIllustrations";
import { Newspaper, CloudSun, TrendingUp, Truck } from "lucide-react";

const priceData = [
  { week: "W1", price: 4.05, low: 3.85, high: 4.25 },
  { week: "W2", price: 4.12, low: 3.90, high: 4.35 },
  { week: "W3", price: 4.08, low: 3.82, high: 4.30 },
  { week: "W4", price: 4.20, low: 3.95, high: 4.45 },
  { week: "W5", price: 4.18, low: 3.88, high: 4.48 },
  { week: "W6", price: 4.25, low: 3.92, high: 4.55 },
  { week: "W7", price: 4.30, low: 3.98, high: 4.60 },
  { week: "W8", price: 4.22, low: 3.90, high: 4.50 },
];

const reasons = [
  { icon: CloudSun, text: "Festive season demand expected to rise 15% 🎉", color: "bg-primary/20" },
  { icon: TrendingUp, text: "Feed costs stable — corn prices holding steady 🌽", color: "bg-secondary" },
  { icon: Truck, text: "Transport fuel costs down 5% this month 🚛", color: "bg-accent/40" },
  { icon: Newspaper, text: "Government subsidy announcement expected next week 📰", color: "bg-muted" },
];

const MarketInsights = () => {
  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">Market Insights 📊</h1>
        <p className="text-muted-foreground text-lg mt-1">What's happening in the chicken world today!</p>
      </motion.div>

      {/* Price Trend Chart */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <div className="flex items-center gap-3 mb-4">
          <ChickenMascot className="w-12 h-12" mood="happy" />
          <h2 className="font-handwriting text-2xl font-bold">Chicken Price Story (8 Weeks) 🐔</h2>
        </div>
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={priceData}>
            <CartesianGrid strokeDasharray="5 5" stroke="#E8E0D0" />
            <XAxis dataKey="week" tick={{ fontFamily: "Quicksand", fontWeight: 600 }} />
            <YAxis domain={[3.5, 5]} tick={{ fontFamily: "Quicksand", fontWeight: 600 }} tickFormatter={(v) => `RM${v}`} />
            <Tooltip
              contentStyle={{ borderRadius: "1.5rem", border: "2px solid #2D3436", fontFamily: "Quicksand" }}
              formatter={(value: number) => [`RM ${value.toFixed(2)}`, "Price"]}
            />
            <Line type="monotone" dataKey="price" stroke="#FB923C" strokeWidth={4} dot={{ r: 6, fill: "#FB923C", stroke: "#2D3436", strokeWidth: 2 }} />
          </LineChart>
        </ResponsiveContainer>
      </motion.div>

      {/* Fan Chart */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <h2 className="font-handwriting text-2xl font-bold mb-4">Price Confidence Range 🎯</h2>
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={priceData}>
            <CartesianGrid strokeDasharray="5 5" stroke="#E8E0D0" />
            <XAxis dataKey="week" tick={{ fontFamily: "Quicksand", fontWeight: 600 }} />
            <YAxis domain={[3.5, 5]} tick={{ fontFamily: "Quicksand", fontWeight: 600 }} tickFormatter={(v) => `RM${v}`} />
            <Tooltip contentStyle={{ borderRadius: "1.5rem", border: "2px solid #2D3436", fontFamily: "Quicksand" }} />
            <Area type="monotone" dataKey="high" stroke="none" fill="#D1FAE5" fillOpacity={0.8} />
            <Area type="monotone" dataKey="low" stroke="none" fill="#FFFBEB" fillOpacity={1} />
            <Line type="monotone" dataKey="price" stroke="#FB923C" strokeWidth={3} dot={false} />
          </AreaChart>
        </ResponsiveContainer>
      </motion.div>

      {/* Why This Price */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6"
      >
        <h2 className="font-handwriting text-2xl font-bold mb-4">Why This Price? 🤔</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {reasons.map((r, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.4 + i * 0.1 }}
              className={`flex items-center gap-3 p-4 rounded-storybook border-2 border-foreground/20 ${r.color}`}
            >
              <r.icon className="w-6 h-6 shrink-0" />
              <p className="font-body font-semibold">{r.text}</p>
            </motion.div>
          ))}
        </div>
      </motion.div>
    </div>
  );
};

export default MarketInsights;
