import React, { createContext, useContext, useState } from "react";
import { Persona, defaultPersonas } from "./personas";

interface PersonaContextType {
  personas: Persona[];
  activePersona: Persona;
  setActivePersona: (p: Persona) => void;
  addPersona: (p: Persona) => void;
}

const PersonaContext = createContext<PersonaContextType | null>(null);

export const PersonaProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [personas, setPersonas] = useState<Persona[]>(defaultPersonas);
  const [activePersona, setActivePersona] = useState<Persona>(defaultPersonas[0]);

  const addPersona = (p: Persona) => {
    setPersonas((prev) => [...prev, p]);
  };

  return (
    <PersonaContext.Provider value={{ personas, activePersona, setActivePersona, addPersona }}>
      {children}
    </PersonaContext.Provider>
  );
};

export const usePersona = () => {
  const ctx = useContext(PersonaContext);
  if (!ctx) throw new Error("usePersona must be used within PersonaProvider");
  return ctx;
};
