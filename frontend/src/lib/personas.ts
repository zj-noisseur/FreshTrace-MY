import farmsData from "@/data/farms.json";
import middlemenData from "@/data/middlemen.json";

export type PersonaRole = "farmer" | "middleman";

export interface Persona {
  id: string;
  name: string;
  role: PersonaRole;
  district: string;
  dun?: string;
  flockSize?: number;
  weeklyCapacity?: number;
  cages?: number;
  houseType?: string;
  avatar: string; // emoji for now
}

const findFarm = (name: string) =>
  (farmsData as any[]).find((farm) => farm["Farm Name"] === name);

const findMiddleman = (name: string) =>
  (middlemenData as any[]).find((middleman) => middleman.name === name);

const farmerSeeds: Persona[] = [
  { id: "f-1", name: "Leelim Poultry Enterprise", role: "farmer", district: "", flockSize: 15000, houseType: "Open", avatar: "👨‍🌾" },
  { id: "f-2", name: "Ng Kean Lee", role: "farmer", district: "", flockSize: 8500, houseType: "Closed", avatar: "🌾" },
  { id: "f-3", name: "DLH Farm Sdn. Bhd", role: "farmer", district: "", flockSize: 22000, houseType: "Closed", avatar: "🐔" },
  { id: "f-4", name: "T&H Hightech Close House", role: "farmer", district: "", flockSize: 12500, houseType: "Closed", avatar: "🏭" },
];

const middlemanSeeds: Persona[] = (middlemenData as any[]).map((middleman, index) => ({
  id: `m-${index + 1}`,
  name: middleman.name,
  role: "middleman",
  district: middleman.district || "",
  weeklyCapacity: 30000,
  cages: 10,
  avatar: "🚚",
}));

const personaSeeds: Persona[] = [...farmerSeeds, ...middlemanSeeds];

export const defaultPersonas: Persona[] = personaSeeds.map((persona) => {
  const farm = persona.role === "farmer" ? findFarm(persona.name) : null;
  const middleman = persona.role === "middleman" ? findMiddleman(persona.name) : null;
  return {
    ...persona,
    district: farm?.District || middleman?.district || persona.district,
    dun: farm?.DUN || persona.dun,
  };
});
