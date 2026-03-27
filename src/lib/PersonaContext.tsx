import React, { createContext, useContext, useState } from "react";
import { Persona, defaultPersonas } from "./personas";

interface PersonaContextType {
  personas: Persona[];
  activePersona: Persona;
  setActivePersona: (p: Persona) => void;
  addPersona: (p: Persona) => void;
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
  
  // Persisted Simulation State
  const [marketData, setMarketData] = useState<any>(null);
  const [hasSimulated, setHasSimulated] = useState<boolean>(false);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);

  const addPersona = (p: Persona) => {
    setPersonas((prev) => [...prev, p]);
  };

  const runSimulation = async (forceDate?: string) => {
    const dateToUse = forceDate || targetDate;
    
    setIsSimulating(true);
    setHasSimulated(false);
    
    try {
      const API_BASE_URL = import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";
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
