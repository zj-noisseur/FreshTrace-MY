import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { usePersona } from "@/lib/PersonaContext";
import { useMemo, useState } from "react";
import farmsData from "@/data/farms.json";
import { ChickenMascot } from "./KampungIllustrations";

const avatars = ["🧑‍🌾", "👨‍🌾", "🌾", "🐓", "🚛", "📦", "🐔", "🏠"];

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export const AddPersonaDialog: React.FC<Props> = ({ open, onOpenChange }) => {
  const { addPersona } = usePersona();
  const [name, setName] = useState("");
  const [role, setRole] = useState<"farmer" | "middleman">("farmer");
  const [district, setDistrict] = useState("");
    const districts = useMemo(() => {
      const list = new Set<string>();
      (farmsData as any[]).forEach((farm) => {
        if (farm.District && farm.District !== "Not Found") {
          list.add(farm.District);
        }
      });
      return Array.from(list).sort();
    }, []);

  const [flockSize, setFlockSize] = useState("");
  const [avatar, setAvatar] = useState("🐓");

  const handleSubmit = async () => {
    if (!name || !district) return;
    await addPersona({
      id: Date.now().toString(),
      name,
      role,
      district,
      flockSize: role === "farmer" ? Number(flockSize) || 5000 : undefined,
      weeklyCapacity: role === "middleman" ? Number(flockSize) || 20000 : undefined,
      avatar,
    });
    onOpenChange(false);
    setName("");
    setDistrict("");
    setFlockSize("");
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-storybook border-2 border-foreground bg-card max-w-md shadow-sticker">
        <DialogHeader>
          <DialogTitle className="font-handwriting text-3xl text-center">Add a New Friend! 🐔</DialogTitle>
        </DialogHeader>
        <div className="flex justify-center">
          <ChickenMascot className="w-20 h-20" mood="happy" />
        </div>
        <div className="space-y-4">
          <div>
            <Label className="font-handwriting text-lg">Pick an Avatar</Label>
            <div className="flex gap-2 mt-1 flex-wrap">
              {avatars.map((a) => (
                <button
                  key={a}
                  onClick={() => setAvatar(a)}
                  className={`text-2xl p-2 rounded-full border-2 transition-all ${avatar === a ? "border-primary bg-primary/10 scale-110" : "border-transparent"}`}
                >
                  {a}
                </button>
              ))}
            </div>
          </div>
          <div>
            <Label className="font-handwriting text-lg">Name</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Pakcik Razak" className="rounded-storybook border-2" />
          </div>
          <div>
            <Label className="font-handwriting text-lg">Role</Label>
            <div className="flex gap-2 mt-1">
              {(["farmer", "middleman"] as const).map((r) => (
                <button
                  key={r}
                  onClick={() => setRole(r)}
                  className={`px-4 py-2 rounded-storybook border-2 font-handwriting text-lg capitalize transition-all ${role === r ? "border-primary bg-primary/10" : "border-input"}`}
                >
                  {r === "farmer" ? "🧑‍🌾 Farmer" : "🚛 Middleman"}
                </button>
              ))}
            </div>
          </div>
          <div>
            <Label className="font-handwriting text-lg">District</Label>
            <Select value={district} onValueChange={setDistrict}>
              <SelectTrigger className="rounded-storybook border-2 mt-1">
                <SelectValue placeholder="Select a district" />
              </SelectTrigger>
              <SelectContent>
                {districts.map((d) => (
                  <SelectItem key={d} value={d}>{d}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label className="font-handwriting text-lg">{role === "farmer" ? "Flock Size (kg)" : "Weekly Capacity (kg)"}</Label>
            <Input value={flockSize} onChange={(e) => setFlockSize(e.target.value)} placeholder="e.g. 10000" type="number" className="rounded-storybook border-2" />
          </div>
          <Button onClick={handleSubmit} className="w-full rounded-storybook text-lg font-handwriting py-6">
            Add Friend! 🎉
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};
