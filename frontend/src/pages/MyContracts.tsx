import { motion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";
import { ScrollText, CheckCircle, Clock, XCircle } from "lucide-react";
import { usePersona } from "@/lib/PersonaContext";

const MyContracts = () => {
  const { activePersona } = usePersona();
  const API_BASE = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";
  const [blocks, setBlocks] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const statusConfig = {
    funding: { icon: Clock, label: "Funding", colorClass: "bg-primary/20 text-primary" },
    bidding: { icon: CheckCircle, label: "Bidding", colorClass: "bg-secondary text-secondary-foreground" },
    pending_signature: { icon: XCircle, label: "Pending Signature", colorClass: "bg-muted text-muted-foreground" },
  };

  useEffect(() => {
    let isCancelled = false;

    const fetchBlocks = async () => {
      setLoading(true);
      setError(null);
      try {
        const response = await fetch(`${API_BASE}/contracts/blocks`);
        if (!response.ok) {
          throw new Error("Failed to load contracts");
        }
        const data = await response.json();
        const nextBlocks = Array.isArray(data.blocks) ? data.blocks : [];
        if (!isCancelled) {
          setBlocks(nextBlocks);
        }
      } catch (err) {
        console.error(err);
        if (!isCancelled) {
          setError("Unable to load contracts right now.");
          setBlocks([]);
        }
      } finally {
        if (!isCancelled) {
          setLoading(false);
        }
      }
    };

    fetchBlocks();
    return () => {
      isCancelled = true;
    };
  }, [API_BASE]);

  const contracts = useMemo(() => {
    if (!blocks.length) return [];
    return blocks.filter((block) => {
      if (activePersona.role === "farmer") {
        const creatorMatch = block.creator === activePersona.name;
        const pledgeMatch = Array.isArray(block.pledges)
          ? block.pledges.some((p: any) => p.farmerName === activePersona.name)
          : false;
        return creatorMatch || pledgeMatch;
      }

      const bidMatch = Array.isArray(block.bids)
        ? block.bids.some((b: any) => b.middlemanName === activePersona.name)
        : false;
      return bidMatch;
    });
  }, [activePersona, blocks]);

  const formatCounterparty = (block: any) => {
    if (activePersona.role === "farmer") {
      const winningBid = Array.isArray(block.bids)
        ? block.bids.find((b: any) => b.status === "won")
        : null;
      if (winningBid) return winningBid.middlemanName;
      const topBid = Array.isArray(block.bids) ? block.bids[0] : null;
      return topBid?.middlemanName || "Open Market";
    }
    return block.creator || "Unknown";
  };

  const formatPrice = (block: any) => {
    const winningBid = Array.isArray(block.bids)
      ? block.bids.find((b: any) => b.status === "won")
      : null;
    const price = winningBid?.bidPrice ?? block.desiredPrice;
    return price ? `RM ${Number(price).toFixed(2)}/kg` : "RM --/kg";
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">My Contracts 📋</h1>
        <p className="text-muted-foreground text-lg mt-1">All your kampung agreements in one place!</p>
      </motion.div>

      {loading && (
        <div className="text-sm text-muted-foreground">Loading your contracts...</div>
      )}
      {error && (
        <div className="text-sm text-destructive">{error}</div>
      )}

      <div className="space-y-4">
        {contracts.map((c, i) => {
          const s = statusConfig[c.status as keyof typeof statusConfig] || statusConfig.funding;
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
                  <p className="text-xs text-muted-foreground">{Array.isArray(c.pickupWeeks) ? c.pickupWeeks.join(", ") : ""}</p>
                </div>
              </div>
              <div className="flex-1 grid grid-cols-2 sm:grid-cols-3 gap-2 text-sm">
                <div><span className="text-muted-foreground">Counterparty:</span> <strong>{formatCounterparty(c)}</strong></div>
                <div><span className="text-muted-foreground">Price:</span> <strong>{formatPrice(c)}</strong></div>
                <div><span className="text-muted-foreground">Qty:</span> <strong>{Number(c.targetVolume || 0).toLocaleString()} kg</strong></div>
              </div>
              <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-semibold ${s.colorClass}`}>
                <StatusIcon className="w-4 h-4" />
                {s.label}
              </span>
            </motion.div>
          );
        })}
        {!loading && !error && contracts.length === 0 && (
          <div className="rounded-storybook border-2 border-dashed border-foreground/30 bg-card p-6 text-center">
            <p className="font-bold">No contracts found</p>
            <p className="text-muted-foreground text-sm">Create a block or place a bid to see contracts here.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default MyContracts;
