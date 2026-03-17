import { motion } from "framer-motion";
import { ScrollText, CheckCircle, Clock, XCircle } from "lucide-react";
import { usePersona } from "@/lib/PersonaContext";

const MyContracts = () => {
  const { activePersona } = usePersona();
  
  const contracts = [
    { id: "FC-2026-001", buyer: "Tauke Ali", price: "RM 4.20/kg", qty: "12,000 kg", status: "active", date: "2026-03-01" },
    { id: "FC-2026-002", buyer: "Perak Collector", price: "RM 4.15/kg", qty: "8,000 kg", status: "completed", date: "2026-02-01" },
    { id: "FC-2025-015", buyer: "Tauke Ali", price: "RM 3.95/kg", qty: "10,000 kg", status: "expired", date: "2025-12-15" },
  ];

  const statusConfig = {
    active: { icon: Clock, label: "Active", colorClass: "bg-primary/20 text-primary" },
    completed: { icon: CheckCircle, label: "Completed", colorClass: "bg-secondary text-secondary-foreground" },
    expired: { icon: XCircle, label: "Expired", colorClass: "bg-muted text-muted-foreground" },
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">My Contracts 📋</h1>
        <p className="text-muted-foreground text-lg mt-1">All your kampung agreements in one place!</p>
      </motion.div>

      <div className="space-y-4">
        {contracts.map((c, i) => {
          const s = statusConfig[c.status as keyof typeof statusConfig];
          const StatusIcon = s.icon;
          return (
            <motion.div
              key={c.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.1 }}
              className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-5 flex flex-col sm:flex-row sm:items-center gap-4"
            >
              <div className="flex items-center gap-3 shrink-0">
                <ScrollText className="w-8 h-8 text-primary" />
                <div>
                  <p className="font-handwriting text-lg font-bold">{c.id}</p>
                  <p className="text-xs text-muted-foreground">{c.date}</p>
                </div>
              </div>
              <div className="flex-1 grid grid-cols-2 sm:grid-cols-3 gap-2 text-sm">
                <div><span className="text-muted-foreground">Buyer:</span> <strong>{c.buyer}</strong></div>
                <div><span className="text-muted-foreground">Price:</span> <strong>{c.price}</strong></div>
                <div><span className="text-muted-foreground">Qty:</span> <strong>{c.qty}</strong></div>
              </div>
              <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-semibold ${s.colorClass}`}>
                <StatusIcon className="w-4 h-4" />
                {s.label}
              </span>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
};

export default MyContracts;
