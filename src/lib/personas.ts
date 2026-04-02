import farmsData from "@/data/farms.json";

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

const personaSeeds: Persona[] = [
  { id: "1", name: "Leelim Poultry Enterprise", role: "farmer", district: "", flockSize: 15000, houseType: "Open", avatar: "👨‍🌾" },
  { id: "2", name: "Ng Kean Lee", role: "farmer", district: "", flockSize: 8500, houseType: "Closed", avatar: "🌾" },
  { id: "3", name: "DLH Farm Sdn. Bhd", role: "farmer", district: "", flockSize: 22000, houseType: "Closed", avatar: "🐔" },
  { id: "4", name: "T&H Hightech Close House", role: "farmer", district: "", flockSize: 12500, houseType: "Closed", avatar: "🏭" },
  { id: "5", name: "Taiping Farm", role: "middleman", district: "", weeklyCapacity: 45000, cages: 18, avatar: "🚚" },
  { id: "6", name: "Segari Poultry & Farm", role: "middleman", district: "", weeklyCapacity: 32000, cages: 12, avatar: "📦" },
];

export const defaultPersonas: Persona[] = personaSeeds.map((persona) => {
  const farm = findFarm(persona.name);
  return {
    ...persona,
    district: farm?.District || persona.district,
    dun: farm?.DUN || persona.dun,
  };
});
