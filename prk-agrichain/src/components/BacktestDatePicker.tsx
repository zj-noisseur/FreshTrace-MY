import React, { useEffect, useState } from "react";
import { usePersona } from "@/lib/PersonaContext";
import { CalendarDays } from "lucide-react";

export const BacktestDatePicker = () => {
  const { targetDate, setTargetDate, runSimulation, hasSimulated, isSimulating } = usePersona();
  const [availableDates, setAvailableDates] = useState<string[]>([]);

  useEffect(() => {
    const fetchDates = async () => {
      try {
        const API_BASE_URL = import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";
        const res = await fetch(`${API_BASE_URL}/available_dates`);
        if (res.ok) {
          const data = await res.json();
          if (data.dates && data.dates.length > 0) {
            setAvailableDates(data.dates);
            if (!targetDate) {
              // Default to the most recent valid date for backtesting
              const latestDate = data.dates[data.dates.length - 1];
              setTargetDate(latestDate);
              
              // On startup, pre-fetch this latest date for a demo showcase!
              if (!hasSimulated && !isSimulating && runSimulation) {
                runSimulation(latestDate);
              }
            }
          }
        }
      } catch (err) {
        console.error("Failed to fetch available dates:", err);
      }
    };
    fetchDates();
  }, [targetDate, setTargetDate, hasSimulated, isSimulating, runSimulation]);

  return (
    <div className="flex items-center gap-2 px-3 py-1 rounded-storybook border-2 border-foreground bg-accent/20 text-sm whitespace-nowrap hidden md:flex">
      <CalendarDays className="w-4 h-4 shrink-0 text-foreground" />
      <span className="font-semibold text-foreground hidden xl:inline">Analyze From: </span>
      <select
        value={targetDate}
        onChange={(e) => setTargetDate(e.target.value)}
        className="bg-transparent border-none outline-none font-bold text-primary cursor-pointer w-28"
      >
        <option value="" disabled>Loading...</option>
        {availableDates.map(d => (
          <option key={d} value={d}>{d}</option>
        ))}
      </select>
    </div>
  );
};