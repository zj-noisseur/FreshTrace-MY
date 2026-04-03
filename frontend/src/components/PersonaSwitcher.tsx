import { motion } from "framer-motion";
import { usePersona } from "@/lib/PersonaContext";
import { Plus } from "lucide-react";
import { useState } from "react";
import { AddPersonaDialog } from "./AddPersonaDialog";

export const PersonaSwitcher = () => {
  const { personas, activePersona, setActivePersona } = usePersona();
  const [dialogOpen, setDialogOpen] = useState(false);

  return (
    <div className="flex items-center gap-3 overflow-x-auto pb-1 px-1">
      {personas.map((p) => {
        const isActive = p.id === activePersona.id;
        return (
          <motion.button
            key={p.id}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => setActivePersona(p)}
            className={`flex items-center gap-2 px-4 py-2 rounded-storybook border-2 whitespace-nowrap transition-all duration-200 ${
              isActive
                ? "border-primary bg-card shadow-sticker scale-105"
                : "border-transparent bg-muted/50 opacity-70 grayscale"
            }`}
          >
            <span className="text-2xl">{p.avatar}</span>
            <div className="text-left">
              <p className="font-handwriting text-base font-bold leading-tight">{p.name}</p>
              <p className="text-xs text-muted-foreground capitalize">{p.role} · {p.district}</p>
            </div>
          </motion.button>
        );
      })}
      <motion.button
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.9 }}
        onClick={() => setDialogOpen(true)}
        className="flex items-center justify-center w-12 h-12 rounded-full border-2 border-dashed border-primary/50 text-primary hover:border-primary hover:bg-primary/10 transition-colors shrink-0"
      >
        <Plus className="w-5 h-5" />
      </motion.button>
      <AddPersonaDialog open={dialogOpen} onOpenChange={setDialogOpen} />
    </div>
  );
};
