import React, { createContext, useContext, useEffect, useState } from "react";
import { Persona, defaultPersonas } from "./personas";

interface PersonaContextType {
  personas: Persona[];
  activePersona: Persona;
  setActivePersona: (p: Persona) => void;
  addPersona: (p: Persona) => Promise<void>;
  targetDate: string;
  setTargetDate: (d: string) => void;
  // Persisted Simulation State
  marketData: any;
  setMarketData: (data: any) => void;
  hasSimulated: boolean;
  setHasSimulated: (v: boolean) => void;
  isSimulating: boolean;
  setIsSimulating: (v: boolean) => void;
  runSimulation: (forceDate?: string) => Promise<void>;
}

const PersonaContext = createContext<PersonaContextType | null>(null);

export const PersonaProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [personas, setPersonas] = useState<Persona[]>(defaultPersonas);
  const [activePersona, setActivePersona] = useState<Persona>(defaultPersonas[0]);
  const [targetDate, setTargetDate] = useState<string>("");
  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";
  
  // Persisted Simulation State
  const [marketData, setMarketData] = useState<any>(null);
  const [hasSimulated, setHasSimulated] = useState<boolean>(false);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);

  const mapApiPersona = (persona: any): Persona => {
    const match = defaultPersonas.find((p) => p.name === persona.name);
    const role = (persona.role === "farmer" || persona.role === "middleman") ? persona.role : (match?.role || "farmer");
    return {
      id: match?.id || `${role}-${persona.name}`,
      name: persona.name,
      role,
      district: persona.district || match?.district || "",
      dun: match?.dun,
      flockSize: match?.flockSize,
      weeklyCapacity: match?.weeklyCapacity,
      cages: match?.cages,
      houseType: match?.houseType,
      avatar: match?.avatar || (role === "farmer" ? "🐓" : "🚚"),
    };
  };

  const seedDefaultPersonas = async () => {
    for (const persona of defaultPersonas) {
      await fetch(`${API_BASE_URL}/personas`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: persona.name,
          role: persona.role,
          district: persona.district,
        }),
      });
    }
  };

  const refreshPersonas = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/personas`);
      if (!response.ok) {
        throw new Error("Failed to fetch personas");
      }
      const data = await response.json();
      const apiPersonas = Array.isArray(data.personas) ? data.personas : [];
      if (!apiPersonas.length) {
        await seedDefaultPersonas();
        const retryResponse = await fetch(`${API_BASE_URL}/personas`);
        if (retryResponse.ok) {
          const retryData = await retryResponse.json();
          const retryPersonas = Array.isArray(retryData.personas) ? retryData.personas : [];
          if (retryPersonas.length) {
            const mapped = retryPersonas.map(mapApiPersona);
            setPersonas(mapped);
            setActivePersona(mapped[0] || defaultPersonas[0]);
            return;
          }
        }
      } else {
        const mapped = apiPersonas.map(mapApiPersona);
        setPersonas(mapped);
        setActivePersona(mapped[0] || defaultPersonas[0]);
        return;
      }
    } catch (error) {
      console.error("Failed to sync personas", error);
    }

    setPersonas(defaultPersonas);
    setActivePersona(defaultPersonas[0]);
  };

  useEffect(() => {
    refreshPersonas();
  }, []);

  const addPersona = async (p: Persona) => {
    try {
      const response = await fetch(`${API_BASE_URL}/personas`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: p.name,
          role: p.role,
          district: p.district,
        }),
      });
      if (!response.ok) {
        throw new Error("Failed to create persona");
      }
      await refreshPersonas();
    } catch (error) {
      console.error("Failed to create persona", error);
      setPersonas((prev) => [...prev, p]);
    }
  };

  const runSimulation = async (forceDate?: string) => {
    const dateToUse = forceDate || targetDate;
    
    setIsSimulating(true);
    setHasSimulated(false);
    
    try {
      const endpoint = "simulate_contract";
      const url = dateToUse ? `${API_BASE_URL}/${endpoint}?target_date=${dateToUse}` : `${API_BASE_URL}/${endpoint}`;
      
      const response = await fetch(url);
      if (response.ok) {
        const data = await response.json();
        setMarketData(data);
        setHasSimulated(true);
      } else {
        console.error("HTTP Error:", response.status);
      }
    } catch (error) {
      console.error("Failed to fetch forecast/simulation:", error);
    } finally {
      setIsSimulating(false);
    }
  };

  return (
    <PersonaContext.Provider value={{ 
      personas, activePersona, setActivePersona, addPersona, targetDate, setTargetDate,
      marketData, setMarketData, hasSimulated, setHasSimulated, isSimulating, setIsSimulating, runSimulation
    }}>
      {children}
    </PersonaContext.Provider>
  );
};

export const usePersona = () => {
  const ctx = useContext(PersonaContext);
  if (!ctx) throw new Error("usePersona must be used within PersonaProvider");
  return ctx;
};
