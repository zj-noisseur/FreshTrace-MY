export type PersonaRole = "farmer" | "middleman";

export interface Persona {
  id: string;
  name: string;
  role: PersonaRole;
  district: string;
  flockSize?: number;
  weeklyCapacity?: number;
  cages?: number;
  houseType?: string;
  avatar: string; // emoji for now
}

export const defaultPersonas: Persona[] = [
  { id: "1", name: "Ahmad Poultry", role: "farmer", district: "Kampar", flockSize: 12000, houseType: "Open", avatar: "🧑‍🌾" },
  { id: "2", name: "Hassan Enterprise", role: "farmer", district: "Gopeng", flockSize: 8500, houseType: "Closed", avatar: "👨‍🌾" },
  { id: "3", name: "Leelim Poultry", role: "farmer", district: "Kampar", flockSize: 15000, avatar: "🌾" },
  { id: "4", name: "Mohd Firdaus", role: "farmer", district: "Gopeng", flockSize: 9000, avatar: "🐓" },
  { id: "5", name: "Tauke Ali", role: "middleman", district: "Ipoh", weeklyCapacity: 45000, cages: 18, avatar: "🚛" },
  { id: "6", name: "Perak Collector", role: "middleman", district: "Ipoh", weeklyCapacity: 32000, cages: 12, avatar: "📦" },
];
