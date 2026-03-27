import codecs

new_str = '''export type PersonaRole = "farmer" | "middleman";

export interface Persona {
  id: string;
  name: string;
  role: PersonaRole;
  district: string;
  dun: string;
  flockSize?: number;
  weeklyCapacity?: number;
  cages?: number;
  houseType?: string;
  avatar: string; // emoji for now
}

export const defaultPersonas: Persona[] = [
  { id: "1", name: "Leelim Poultry Enterprise", role: "farmer", district: "Kerian", dun: "N.11 Gunong Semanggol", flockSize: 15000, houseType: "Open", avatar: "?????" },
  { id: "2", name: "Ng Kean Lee Farm", role: "farmer", district: "Larut Dan Matang", dun: "N.13 Kuala Sepetang", flockSize: 8500, houseType: "Closed", avatar: "??" },
  { id: "3", name: "DLH Farm Sdn. Bhd", role: "farmer", district: "Manjung", dun: "N.37 Pantai Remis", flockSize: 22000, houseType: "Closed", avatar: "??" },
  { id: "4", name: "T&H Hightech Close House", role: "farmer", district: "Kerian", dun: "N.10 Alor Pongsu", flockSize: 12500, houseType: "Closed", avatar: "??" },
  { id: "5", name: "Taiping Chicken Distribution", role: "middleman", district: "Larut Dan Matang", dun: "N.18 Aulong", weeklyCapacity: 45000, cages: 18, avatar: "??" },
  { id: "6", name: "Southern Perak Collector", role: "middleman", district: "Manjung", dun: "N.51 Pasir Panjang", weeklyCapacity: 32000, cages: 12, avatar: "??" },
];
'''

with codecs.open('prk-agrichain/src/lib/personas.ts', 'w', encoding='utf-8') as f:
    f.write(new_str)

print('Updated personas.ts successfully')
