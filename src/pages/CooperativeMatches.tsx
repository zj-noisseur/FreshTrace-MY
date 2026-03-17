import { motion } from "framer-motion";
import { MapPin, Users, Truck } from "lucide-react";
import { KampungHouse, CoconutTree } from "@/components/KampungIllustrations";

const coopBlocks = [
  { name: "Kampar Friends Block", members: ["Ahmad Poultry", "Leelim Poultry"], totalKg: 27000, distance: "5 km", district: "Kampar" },
  { name: "Gopeng United Block", members: ["Hassan Enterprise", "Mohd Firdaus"], totalKg: 17500, distance: "8 km", district: "Gopeng" },
  { name: "Perak Valley Block", members: ["Ahmad Poultry", "Hassan Enterprise", "Leelim Poultry", "Mohd Firdaus"], totalKg: 44500, distance: "15 km", district: "Kampar–Gopeng" },
];

const mapPins = [
  { name: "Kampar", x: 35, y: 40, emoji: "🌾" },
  { name: "Gopeng", x: 55, y: 55, emoji: "🏘️" },
  { name: "Ipoh", x: 50, y: 25, emoji: "🏙️" },
];

const CooperativeMatches = () => {
  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">Cooperative Friends 🤝</h1>
        <p className="text-muted-foreground text-lg mt-1">Stronger together — find your kampung block!</p>
      </motion.div>

      {/* Illustrated Map */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6 relative"
      >
        <h2 className="font-handwriting text-2xl font-bold mb-4">Perak Map 🗺️</h2>
        <div className="relative w-full h-64 bg-secondary/30 rounded-storybook border-2 border-foreground/20 overflow-hidden">
          {/* Background illustrations */}
          <div className="absolute left-2 bottom-2 opacity-30"><KampungHouse className="w-20 h-16" /></div>
          <div className="absolute right-8 bottom-0 opacity-25"><CoconutTree className="w-12 h-20" /></div>
          {/* Hills */}
          <svg className="absolute inset-0 w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
            <path d="M0 80 Q15 60 30 75 Q50 55 70 70 Q85 60 100 75 L100 100 L0 100Z" fill="#D1FAE5" opacity="0.4" />
          </svg>

          {/* Map pins */}
          {mapPins.map((pin, i) => (
            <motion.div
              key={pin.name}
              initial={{ scale: 0, y: -20 }}
              animate={{ scale: 1, y: 0 }}
              transition={{ delay: 0.3 + i * 0.15, type: "spring", bounce: 0.5 }}
              className="absolute flex flex-col items-center"
              style={{ left: `${pin.x}%`, top: `${pin.y}%`, transform: "translate(-50%, -50%)" }}
            >
              <div className="bg-card border-2 border-foreground rounded-full px-3 py-1 shadow-sticker">
                <span className="text-xl">{pin.emoji}</span>
                <span className="font-handwriting font-bold text-sm ml-1">{pin.name}</span>
              </div>
              <MapPin className="w-5 h-5 text-primary mt-1" />
            </motion.div>
          ))}

          {/* Connecting lines */}
          <svg className="absolute inset-0 w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
            <line x1="35" y1="40" x2="55" y2="55" stroke="#FB923C" strokeWidth="0.5" strokeDasharray="2 2" />
            <line x1="55" y1="55" x2="50" y2="25" stroke="#FB923C" strokeWidth="0.5" strokeDasharray="2 2" />
            <line x1="35" y1="40" x2="50" y2="25" stroke="#FB923C" strokeWidth="0.5" strokeDasharray="2 2" />
          </svg>
        </div>
      </motion.div>

      {/* Cooperative Blocks */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {coopBlocks.map((block, i) => (
          <motion.div
            key={block.name}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 + i * 0.1 }}
            className="rounded-storybook border-2 border-foreground bg-card shadow-sticker hover:shadow-sticker-hover transition-shadow p-5"
          >
            <h3 className="font-handwriting text-xl font-bold mb-2">{block.name}</h3>
            <div className="space-y-2 text-sm">
              <div className="flex items-center gap-2">
                <Users className="w-4 h-4 text-muted-foreground" />
                <span>{block.members.length} friends joined</span>
              </div>
              <div className="flex items-center gap-2">
                <Truck className="w-4 h-4 text-muted-foreground" />
                <span>{block.totalKg.toLocaleString()} kg total</span>
              </div>
              <div className="flex items-center gap-2">
                <MapPin className="w-4 h-4 text-muted-foreground" />
                <span>{block.distance} · {block.district}</span>
              </div>
            </div>
            <div className="flex flex-wrap gap-1 mt-3">
              {block.members.map((m) => (
                <span key={m} className="px-2 py-0.5 rounded-full bg-secondary text-xs font-semibold border border-foreground/20">
                  🧑‍🌾 {m}
                </span>
              ))}
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
};

export default CooperativeMatches;
