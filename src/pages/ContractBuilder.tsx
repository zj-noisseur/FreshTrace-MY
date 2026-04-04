import { useState, useMemo, useRef, useEffect } from "react";
import { motion } from "framer-motion";
import { usePersona } from "@/lib/PersonaContext";
import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/use-toast";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from "@/components/ui/card";
import { Slider } from "@/components/ui/slider";
import { Calendar } from "@/components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { format, isValid, parseISO } from "date-fns";
import { Lock, Users, Gavel, MapPin, CheckCircle2, CalendarIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import Map, { Marker, NavigationControl, Source, Layer, FillLayer, LineLayer } from "react-map-gl";
import "mapbox-gl/dist/mapbox-gl.css";
import farmsData from "@/data/farms.json";
import middlemenData from "@/data/middlemen.json";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_API_KEY || import.meta.env.MAPBOX_API_KEY;
const API_BASE = import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";

const filterLayerFill: FillLayer = {
  id: "district-boundary-fill",
  type: "fill",
  paint: { "fill-color": "#e11d48", "fill-opacity": 0.15 }
};

const filterLayerLine: LineLayer = {
  id: "district-boundary-line",
  type: "line",
  paint: { "line-color": "#e11d48", "line-width": 2, "line-dasharray": [2, 2] }
};

const initialBlocks: any[] = [];
const fallbackBlocks = buildFallbackBlocks();

function buildFallbackBlocks() {
  const farms = (farmsData as any[])
    .map((farm) => ({
      name: farm["Farm Name"],
      district: farm["District"],
      lat: farm["Latitude"],
      lng: farm["Longitude"],
    }))
    .filter((farm) => farm.name && farm.district && Number.isFinite(farm.lat) && Number.isFinite(farm.lng));

  const middlemen = (middlemenData as any[]).map((middleman) => ({
    name: middleman.name,
    district: middleman.district,
    lat: middleman.latitude,
    lng: middleman.longitude,
  }));

  const findFarmByDistrict = (district: string, exclude: string[] = []) => {
    return farms.find((farm) => farm.district === district && !exclude.includes(farm.name)) || farms.find((farm) => !exclude.includes(farm.name));
  };

  const pickMiddleman = (index: number) => middlemen[index % middlemen.length];

  const farmA = findFarmByDistrict("Kerian") || farms[0];
  const farmB = findFarmByDistrict(farmA?.district || "", [farmA?.name].filter(Boolean));
  const farmC = findFarmByDistrict("Manjung") || farms[1];
  const farmD = findFarmByDistrict("Larut Dan Matang") || farms[2];

  const middlemanA = pickMiddleman(0);
  const middlemanB = pickMiddleman(3);
  const middlemanC = pickMiddleman(5);

  if (!farmA || !farmB || !farmC || !farmD || middlemen.length === 0) {
    return [];
  }

  return [
    {
      id: "fallback-a",
      districts: [farmA.district],
      targetVolume: 50000,
      currentVolume: 32000,
      desiredPrice: 4.2,
      pickupWeeks: ["Week 42", "Week 43"],
      status: "funding",
      creator: farmA.name,
      terms: "Delivery to Ipoh collection point weekly.",
      pledges: [
        { farmerName: farmA.name, amount: 14000, prefDate: "Week 42" },
        { farmerName: farmB.name, amount: 18000, prefDate: "Week 43" },
      ],
      bids: [],
      markers: [
        { lng: farmA.lng, lat: farmA.lat },
        { lng: farmB.lng, lat: farmB.lat },
      ],
    },
    {
      id: "fallback-b",
      districts: [farmC.district],
      targetVolume: 80000,
      currentVolume: 80000,
      desiredPrice: 4.32,
      pickupWeeks: ["Week 44"],
      status: "bidding",
      creator: farmC.name,
      terms: "Delivery direct to processing plant.",
      pledges: [
        { farmerName: farmC.name, amount: 50000, prefDate: "Week 44" },
        { farmerName: farmD.name, amount: 30000, prefDate: "Week 44" },
      ],
      bids: [
        { middlemanName: middlemanA.name, bidPrice: 4.35, status: "pending" },
        { middlemanName: middlemanB.name, bidPrice: 4.4, status: "pending" },
      ],
      markers: [
        { lng: farmC.lng, lat: farmC.lat },
        { lng: middlemanA.lng, lat: middlemanA.lat },
      ],
    },
    {
      id: "fallback-c",
      districts: [farmD.district],
      targetVolume: 40000,
      currentVolume: 40000,
      desiredPrice: 4.4,
      pickupWeeks: ["Week 45"],
      status: "pending_signature",
      creator: farmD.name,
      terms: "Standard Grade A Only, Farm-Gate Pickup",
      pledges: [
        { farmerName: farmD.name, amount: 20000, prefDate: "Week 45" },
        { farmerName: farmA.name, amount: 20000, prefDate: "Week 45" },
      ],
      bids: [
        { middlemanName: middlemanC.name, bidPrice: 4.55, status: "won" },
        { middlemanName: middlemanB.name, bidPrice: 4.45, status: "lost" },
      ],
      markers: [
        { lng: farmD.lng, lat: farmD.lat },
        { lng: middlemanC.lng, lat: middlemanC.lat },
      ],
    },
  ];
}

const ContractBuilder = () => {
  const { activePersona, targetDate } = usePersona();
  const isFarmer = activePersona.role === "farmer";
  const { toast } = useToast();

  const [blocks, setBlocks] = useState(initialBlocks);
  const [selectedBlock, setSelectedBlock] = useState<any>(null);
  const detailsRef = useRef<HTMLDivElement>(null);
  const hasLoadedRef = useRef(false);
  const baseDate = useMemo(() => {
    const parsed = targetDate ? parseISO(targetDate) : new Date();
    return isValid(parsed) ? new Date(parsed.setHours(0, 0, 0, 0)) : new Date(new Date().setHours(0, 0, 0, 0));
  }, [targetDate]);
  
  // Pledge Form State
  const [pledgeAmount, setPledgeAmount] = useState<number>(5000);
  const [pledgeDate, setPledgeDate] = useState<Date | undefined>(undefined);

  // Create Block Form State
  const [newTargetVolume, setNewTargetVolume] = useState<number>(50000);
  const [myPledgeVolume, setMyPledgeVolume] = useState<number>(10000);
  const [newPrice, setNewPrice] = useState<number>(4.20);
  const [newDate, setNewDate] = useState<Date | undefined>(new Date());
  const [newTerm, setNewTerm] = useState("Standard Grades Only");

  // Bid Form State
  const [bidPrice, setBidPrice] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmContext, setConfirmContext] = useState<null | {
    type: "pledge" | "bid";
    message: string;
  }>(null);

  const fetchBlocks = async () => {
    try {
      const response = await fetch(`${API_BASE}/contracts/blocks`);
      if (!response.ok) {
        throw new Error("Failed to load blocks");
      }
      const data = await response.json();
      const nextBlocks = Array.isArray(data.blocks) ? data.blocks : [];
      if (!nextBlocks.length && !hasLoadedRef.current) {
        hasLoadedRef.current = true;
        setBlocks(fallbackBlocks);
        setSelectedBlock(fallbackBlocks[0] || null);
        return;
      }

      setBlocks(nextBlocks);

      if (!hasLoadedRef.current) {
        hasLoadedRef.current = true;
        setSelectedBlock(nextBlocks[0] || null);
        return;
      }

      if (selectedBlock?.id) {
        const updated = nextBlocks.find((block: any) => block.id === selectedBlock.id);
        setSelectedBlock(updated || null);
      }
    } catch (error) {
      console.error(error);
      if (!hasLoadedRef.current) {
        hasLoadedRef.current = true;
        setSelectedBlock(null);
      }
      setBlocks(fallbackBlocks);
    }
  };

  useEffect(() => {
    fetchBlocks();
  }, []);

  const handleSelectBlock = (block: any) => {
    setSelectedBlock(block);
    setTimeout(() => {
      detailsRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, 100);
  };

  const openMismatchConfirm = (type: "pledge" | "bid", block: any) => {
    const districts = Array.isArray(block?.districts) ? block.districts : [];
    const personaDistrict = activePersona.district;
    const mismatchMessage = `Your district (${personaDistrict}) is outside this block's districts (${districts.join(", ")}). Proceed anyway?`;
    setConfirmContext({ type, message: mismatchMessage });
    setConfirmOpen(true);
  };

  const submitPledge = async (confirmMismatch: boolean) => {
    if (!pledgeDate) return alert("Please pick a pledge date.");
    if (!selectedBlock) return;
    const districts = Array.isArray(selectedBlock.districts) ? selectedBlock.districts : [];
    if (!confirmMismatch && activePersona.district && !districts.includes(activePersona.district)) {
      openMismatchConfirm("pledge", selectedBlock);
      return;
    }
    const formattedPledgeDate = format(pledgeDate, "PPP");
    try {
      const response = await fetch(`${API_BASE}/contracts/pledges`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          block_id: selectedBlock.id,
          farmer_name: activePersona.name,
          amount: Number(pledgeAmount),
          pref_date: formattedPledgeDate,
          confirm_mismatch: confirmMismatch,
        }),
      });
      if (!response.ok) {
        if (response.status === 409) {
          let detail = "";
          try {
            const data = await response.json();
            detail = data?.detail || "";
          } catch (parseError) {
            console.error(parseError);
          }
          setConfirmContext({
            type: "pledge",
            message: detail || "This pledge is outside the block's districts. Proceed anyway?",
          });
          setConfirmOpen(true);
          return;
        }
        throw new Error("Failed to save pledge");
      }
      await fetchBlocks();
      if (confirmMismatch) {
        toast({ title: "Pledge saved with district override" });
      }
      setSelectedBlock(null);
      setPledgeAmount(5000);
      setPledgeDate(undefined);
    } catch (error) {
      console.error(error);
      alert("Unable to save pledge right now.");
    }
  };

  const handlePledge = async () => {
    await submitPledge(false);
  };

  const handleCreateBlock = async () => {
    if (!newDate) return alert("Please select a date.");
    const formattedWeek = `Week ${format(newDate, "w")} (${format(newDate, "MMM d")})`;
    try {
      const response = await fetch(`${API_BASE}/contracts/blocks`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          districts: [activePersona.district],
          target_volume: newTargetVolume,
          current_volume: myPledgeVolume,
          desired_price: newPrice,
          pickup_weeks: [formattedWeek],
          creator: activePersona.name,
          terms: newTerm,
          markers: [{ lng: 100.5, lat: 4.5 }],
          pledges: [
            { farmer_name: activePersona.name, amount: myPledgeVolume, pref_date: formattedWeek },
          ],
        }),
      });
      if (!response.ok) {
        throw new Error("Failed to create block");
      }
      await fetchBlocks();
      setNewTargetVolume(50000);
      setMyPledgeVolume(10000);
      setNewPrice(4.20);
      setNewDate(new Date());
    } catch (error) {
      console.error(error);
      alert("Unable to publish the block right now.");
    }
  };

  const generateBlockName = (block: any) => {
    const uniqueFarmers = Array.from(new Set(block.pledges.map((p: any) => p.farmerName)));
    return `${uniqueFarmers.join(", ")} - ${block.districts.join(" & ")}`;
  };

  const submitBid = async (confirmMismatch: boolean) => {
    if (!selectedBlock) return;
    const districts = Array.isArray(selectedBlock.districts) ? selectedBlock.districts : [];
    if (!confirmMismatch && activePersona.district && !districts.includes(activePersona.district)) {
      openMismatchConfirm("bid", selectedBlock);
      return;
    }
    try {
      const response = await fetch(`${API_BASE}/contracts/bids`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          block_id: selectedBlock.id,
          middleman_name: activePersona.name,
          bid_price: Number(bidPrice),
          status: "pending",
          confirm_mismatch: confirmMismatch,
        }),
      });
      if (!response.ok) {
        if (response.status === 409) {
          let detail = "";
          try {
            const data = await response.json();
            detail = data?.detail || "";
          } catch (parseError) {
            console.error(parseError);
          }
          setConfirmContext({
            type: "bid",
            message: detail || "This bid is outside the block's districts. Proceed anyway?",
          });
          setConfirmOpen(true);
          return;
        }
        throw new Error("Failed to save bid");
      }
      await fetchBlocks();
      if (confirmMismatch) {
        toast({ title: "Bid saved with district override" });
      }
      setSelectedBlock(null);
      setBidPrice("");
    } catch (error) {
      console.error(error);
      alert("Unable to submit the bid right now.");
    }
  };

  const handleBid = async () => {
    await submitBid(false);
  };

  const districtFilter = useMemo(() => {
    if (!selectedBlock) return ["in", "name", ""];
    return ["in", "name", ...selectedBlock.districts];
  }, [selectedBlock]);

  return (
    <div className="max-w-6xl mx-auto space-y-6 pb-20">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">
          {isFarmer ? "AgriChain Collective Blocks 🤝" : "Open Market Bidding ⚖️"}
        </h1>
        <p className="text-muted-foreground mt-1">
          {isFarmer 
            ? "Pool your volume together to negotiate better contracts like Kickstarter!" 
            : "Bid on collective pools of farmers. Highest ex-farm price bid wins the contract."}
        </p>
      </motion.div>

      {isFarmer ? (
        <Tabs defaultValue="explore" className="w-full mt-6">
          <TabsList className="mb-4">
            <TabsTrigger value="explore">Explore Open Blocks</TabsTrigger>
            <TabsTrigger value="create">Start a New Block</TabsTrigger>
          </TabsList>
          
          <TabsContent value="explore" className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {blocks.map((block) => {
              const progressPercentage = Math.min((block.currentVolume / block.targetVolume) * 100, 100);
              const highestBid = block.bids.length > 0 ? Math.max(...block.bids.map((b: any) => b.bidPrice)) : null;
              return (
                <Card key={block.id} className="rounded-storybook border-2 border-foreground/30 shadow-sticker">
                  <CardHeader>
                    <div className="flex justify-between items-start">
                      <CardTitle className="font-handwriting text-2xl pr-4 leading-tight">{generateBlockName(block)}</CardTitle>
                      <div className="flex gap-2 shrink-0">
                        <Badge variant="secondary" className="bg-primary/20">RM {block.desiredPrice.toFixed(2)}/kg</Badge>
                        <Badge variant="outline" className={block.status === "funding" ? "border-orange-300 text-orange-700" : block.status === "bidding" ? "border-red-300 text-red-700" : "border-green-300 text-green-700"}>
                          {block.status === "funding" ? "Funding" : block.status === "bidding" ? "Bidding" : "Pending Signature"}
                        </Badge>
                      </div>
                    </div>
                    <p className="text-sm text-muted-foreground flex items-center gap-1 mt-2">
                      <MapPin className="w-4 h-4" /> {block.districts.join(", ")}
                    </p>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div>
                      <div className="flex justify-between text-sm mb-1 font-semibold">
                        <span>{(block.currentVolume / 1000).toFixed(1)}k kg Pledged</span>
                        <span>Goal: {(block.targetVolume / 1000).toFixed(1)}k kg</span>
                      </div>
                      <Progress value={progressPercentage} className="h-3" />
                      <p className="text-xs text-muted-foreground mt-1 text-right">{progressPercentage.toFixed(0)}% Funded</p>
                    </div>
                    <p className="text-sm border-t pt-2 mt-2">
                      {block.status === "funding" ? (
                        <strong>{block.bids.length} interested bidder{block.bids.length === 1 ? "" : "s"} (pre-bidding interest)</strong>
                      ) : block.status === "pending_signature" ? (
                        <strong>Winning Bid: RM {block.bids.find((b: any) => b.status === "won")?.bidPrice.toFixed(2)}/kg</strong>
                      ) : (
                        <strong>Current Highest Bid: {highestBid ? `RM ${highestBid.toFixed(2)}/kg` : "No bids yet"}</strong>
                      )}
                    </p>
                    <div className="flex -space-x-2">
                       {block.pledges.map((p, i) => (
                         <div key={i} className="w-8 h-8 rounded-full bg-secondary border-2 border-background flex items-center justify-center text-xs font-bold" title={p.farmerName}>
                           🧑‍🌾
                         </div>
                       ))}
                    </div>
                  </CardContent>
                  <CardFooter>
                    <Button onClick={() => handleSelectBlock(block)} className="w-full rounded-storybook font-bold">
                      {block.status === "funding" ? "View Details & Pledge" : "View Details"}
                    </Button>
                  </CardFooter>
                </Card>
              );
            })}
          </TabsContent>

          <TabsContent value="create">
             <Card className="rounded-storybook border-2 border-foreground/30 bg-card p-6 shadow-sticker max-w-xl">
               <h2 className="font-handwriting text-2xl font-bold mb-4">Launch a Collective Pool 🚀</h2>
               <div className="space-y-6">
                 <div>
                   <Label className="flex justify-between">
                     <span>Target Total Volume (kg)</span>
                     <span className="font-bold">{newTargetVolume.toLocaleString()} kg</span>
                   </Label>
                   <Slider 
                     value={[newTargetVolume]} 
                     onValueChange={(v) => setNewTargetVolume(v[0])} 
                     max={200000} 
                     step={5000}
                     className="mt-3"
                   />
                 </div>
                 
                 <div>
                   <Label className="flex justify-between">
                     <span>Your Pledge Volume (kg)</span>
                     <span className="font-bold text-primary">{myPledgeVolume.toLocaleString()} kg</span>
                   </Label>
                   <Slider 
                     value={[myPledgeVolume]} 
                     onValueChange={(v) => setMyPledgeVolume(v[0])} 
                     max={newTargetVolume} 
                     step={1000}
                     className="mt-3"
                   />
                 </div>

                 <div>
                   <Label className="flex justify-between">
                     <span>Desired Lock Price (RM/kg)</span>
                     <span className="font-bold text-green-600">RM {newPrice.toFixed(2)}</span>
                   </Label>
                   <Slider 
                     value={[newPrice]} 
                     onValueChange={(v) => setNewPrice(v[0])} 
                     min={3.00}
                     max={6.00} 
                     step={0.05}
                     className="mt-3"
                   />
                 </div>

                 <div>
                   <Label>Primary Pickup Window</Label>
                   <Popover>
                     <PopoverTrigger asChild>
                       <Button
                         variant={"outline"}
                         className={cn(
                           "w-full justify-start text-left font-normal mt-2 border-2",
                           !newDate && "text-muted-foreground"
                         )}
                       >
                         <CalendarIcon className="mr-2 h-4 w-4" />
                         {newDate ? format(newDate, "PPP") : <span>Pick a date</span>}
                       </Button>
                     </PopoverTrigger>
                     <PopoverContent className="w-auto p-0">
                       <Calendar
                         mode="single"
                         selected={newDate}
                         onSelect={setNewDate}
                         disabled={(date) => date < baseDate}
                         initialFocus
                       />
                     </PopoverContent>
                   </Popover>
                 </div>
                 <div>
                   <Label>Core Terms</Label>
                   <Select onValueChange={setNewTerm} defaultValue={newTerm}>
                     <SelectTrigger className="mt-2"><SelectValue placeholder="Select rules..." /></SelectTrigger>
                     <SelectContent>
                       <SelectItem value="Standard Grade A Only, Farm-Gate Pickup">Standard Grade A Only, Farm-Gate Pickup</SelectItem>
                       <SelectItem value="Mixed Grades, Deliver to Hub">Mixed Grades, Deliver to Hub</SelectItem>
                     </SelectContent>
                   </Select>
                 </div>
                 <Button onClick={handleCreateBlock} className="w-full rounded-storybook mt-4 text-lg">
                   Publish Network Proposal 📢
                 </Button>
               </div>
             </Card>
          </TabsContent>
        </Tabs>
      ) : (
        /* MIDDLEMAN VIEW */
        <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-4">
            {blocks.map((block) => {
              const progressPercentage = Math.min((block.currentVolume / block.targetVolume) * 100, 100);
              return (
              <Card key={block.id} className={`rounded-storybook border-2 ${block.status === "pending_signature" ? "border-green-500 bg-green-50" : "border-primary bg-primary/5"} shadow-sticker`}>
                 <CardHeader>
                    <div className="flex justify-between items-start">
                      <CardTitle className="font-handwriting text-2xl pr-4 leading-tight">{generateBlockName(block)}</CardTitle>
                      <Badge variant={block.status === "pending_signature" ? "outline" : block.status === "bidding" ? "destructive" : "secondary"} className={`shrink-0 ${block.status === "bidding" ? "animate-pulse" : block.status === "pending_signature" ? "bg-green-100 text-green-800" : "bg-orange-100 text-orange-800"}`}>
                        {block.status === "pending_signature" ? "Pending Signatures" : block.status === "bidding" ? "Open Bidding" : "Funding in Progress"}
                      </Badge>
                    </div>
                    <p className="text-sm text-muted-foreground flex items-center gap-1 mt-2">
                      <MapPin className="w-4 h-4" /> {block.districts.join(", ")}
                    </p>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    <div>
                      <div className="flex justify-between text-sm mb-1 font-semibold">
                        <span>{(block.currentVolume / 1000).toFixed(1)}k kg Pledged</span>
                        <span>Goal: {(block.targetVolume / 1000).toFixed(1)}k kg</span>
                      </div>
                      <Progress value={progressPercentage} className="h-3" />
                      <p className="text-xs text-muted-foreground mt-1 text-right">{progressPercentage.toFixed(0)}% Funded</p>
                    </div>
                    <p className="font-semibold text-lg flex justify-between">
                      Volume: <span>{(block.targetVolume / 1000).toFixed(1)}k kg secured</span>
                    </p>
                    <p className="text-sm"><strong>Farmers:</strong> {block.pledges.length} verified producers</p>
                    <p className="text-sm border-t pt-2 mt-2">
                       {block.status === "funding"
                         ? <strong>Funding still in progress. Bidding opens once target volume is reached.</strong>
                         : block.status === "pending_signature" 
                         ? <strong>Winning Bid: RM {block.bids.find(b => b.status === "won")?.bidPrice.toFixed(2)}/kg by {block.bids.find(b => b.status === "won")?.middlemanName}</strong> 
                         : <strong>Current Highest Bid: {block.bids.length > 0 ? `RM ${Math.max(...block.bids.map(b => b.bidPrice)).toFixed(2)}/kg` : "No bids yet"}</strong>}
                    </p>
                  </CardContent>
                  <CardFooter>
                    <Button onClick={() => handleSelectBlock(block)} className="w-full rounded-storybook font-bold">
                      {block.status === "pending_signature" ? "View Completed Bid" : block.status === "bidding" ? "Review & Submit Bid ⚖️" : "View Funding Progress"}
                    </Button>
                  </CardFooter>
              </Card>
              );
            })}
            {blocks.length === 0 && (
              <p className="text-muted-foreground">No blocks are currently fully funded and open for bidding.</p>
            )}
        </div>
      )}

      {/* Selected Block Details Inline */}
      {selectedBlock && (
        <motion.div 
          ref={detailsRef}
          initial={{ opacity: 0, y: 20 }} 
          animate={{ opacity: 1, y: 0 }}
          className="mt-8 pt-4 border-t-4 border-foreground/10"
        >
          <Card className="rounded-storybook border-2 border-foreground bg-card shadow-sticker p-6 md:p-8">
              <div className="flex flex-col md:flex-row md:justify-between md:items-start gap-4 mb-6">
                <div>
                  <h2 className="font-handwriting text-3xl md:text-4xl font-bold max-w-2xl leading-tight">{generateBlockName(selectedBlock)}</h2>
                  <p className="text-muted-foreground text-lg mt-2">Initiated by {selectedBlock.creator}</p>
                </div>
                <Button variant="outline" size="sm" onClick={() => setSelectedBlock(null)} className="rounded-storybook border-2 shrink-0">
                  Close Details ✖️
                </Button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                <div className="space-y-6">
                  <div className="bg-muted rounded-xl p-5 border-2 border-foreground/10">
                    <h4 className="font-bold mb-3 flex items-center gap-2 text-lg"><Lock className="w-5 h-5"/> Objective</h4>
                    <p className="text-base mb-1"><strong>Target Volume:</strong> {selectedBlock.targetVolume.toLocaleString()} kg</p>
                    <p className="text-base mb-1"><strong>Asking Price:</strong> RM {selectedBlock.desiredPrice.toFixed(2)}/kg</p>
                    <p className="text-base mt-3 pt-3 border-t border-foreground/10"><strong>Core Terms:</strong> {selectedBlock.terms}</p>
                  </div>

                  <div>
                    <h4 className="font-bold flex items-center gap-2 mb-3 text-lg"><Users className="w-5 h-5"/> Committed Farmers</h4>
                    <ul className="space-y-2 max-h-[200px] overflow-y-auto pr-2">
                      {selectedBlock.pledges.map((p: any, i: number) => (
                        <li key={i} className="flex justify-between items-center bg-background border-2 border-foreground/10 rounded-lg p-3">
                          <span className="font-medium">🧑‍🌾 {p.farmerName}</span>
                          <span className="font-bold bg-primary/10 px-2 py-1 rounded">{p.amount.toLocaleString()} kg</span>
                        </li>
                      ))}
                    </ul>

                    {selectedBlock.bids && selectedBlock.bids.length > 0 && (
                      <div className="mt-6">
                        <h4 className="font-bold flex items-center gap-2 mb-3 text-lg"><Gavel className="w-5 h-5 text-destructive"/> Interested Bidders</h4>
                        <ul className="space-y-2 max-h-[200px] overflow-y-auto pr-2">
                          {selectedBlock.bids.map((b: any, i: number) => (
                            <li key={i} className="flex justify-between items-center bg-background border-2 border-destructive/20 rounded-lg p-3">
                              <span className="font-medium">🏢 {b.middlemanName}</span>
                              <span className="font-bold bg-destructive/10 text-destructive px-2 py-1 rounded">RM {b.bidPrice.toFixed(2)}/kg</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>

                <div className="space-y-6 flex flex-col">
                  {/* Map Viewer */}
                  <div className="rounded-storybook border-2 border-foreground/30 overflow-hidden shadow-sm h-[250px] relative">
                    {MAPBOX_TOKEN ? (
                      <Map
                        initialViewState={{ longitude: selectedBlock.markers[0].lng, latitude: selectedBlock.markers[0].lat, zoom: 8 }}
                        mapboxAccessToken={MAPBOX_TOKEN}
                        mapStyle="mapbox://styles/mapbox/outdoors-v12"
                      >
                        <Source id="district-source" type="geojson" data="/malaysia.district.geojson">
                          <Layer {...filterLayerFill} filter={districtFilter} />
                          <Layer {...filterLayerLine} filter={districtFilter} />
                        </Source>
                      </Map>
                    ) : (
                      <div className="bg-muted w-full h-full flex items-center justify-center p-4 text-xs text-center border-l">Mapbox Key Required</div>
                    )}
                  </div>

                  {/* Action Section based on Persona */}
                  <div className="mt-auto pt-6 border-t-2 border-dashed border-foreground/20">
                    {isFarmer ? (
                      selectedBlock.status === "funding" ? (
                        <div className="space-y-4">
                          <h4 className="font-handwriting text-2xl font-bold">Join this Block!</h4>
                          <div>
                            <Label className="flex justify-between text-sm font-semibold">
                              <span>Your Pledge Vol.</span>
                              <span>{pledgeAmount.toLocaleString()} kg</span>
                            </Label>
                            <Slider
                              value={[pledgeAmount]}
                              onValueChange={(v) => setPledgeAmount(v[0])}
                              min={1000}
                              max={Math.max(1000, selectedBlock.targetVolume - selectedBlock.currentVolume)}
                              step={500}
                              className="mt-3"
                            />
                          </div>
                          <div>
                            <Label className="text-sm font-semibold">Preferred Pickup Date</Label>
                            <Popover>
                              <PopoverTrigger asChild>
                                <Button
                                  variant="outline"
                                  className={cn(
                                    "w-full justify-start text-left font-normal mt-2 border-2",
                                    !pledgeDate && "text-muted-foreground"
                                  )}
                                >
                                  <CalendarIcon className="mr-2 h-4 w-4" />
                                  {pledgeDate ? format(pledgeDate, "PPP") : <span>Pick a date</span>}
                                </Button>
                              </PopoverTrigger>
                              <PopoverContent className="w-auto p-0">
                                <Calendar
                                  mode="single"
                                  selected={pledgeDate}
                                  onSelect={setPledgeDate}
                                  disabled={(date) => date < baseDate}
                                  initialFocus
                                />
                              </PopoverContent>
                            </Popover>
                          </div>
                          <Button onClick={handlePledge} size="lg" className="w-full font-bold bg-primary hover:bg-primary/90 text-primary-foreground text-lg rounded-storybook">
                            Submit Pledge 💸
                          </Button>
                        </div>
                      ) : selectedBlock.status === "pending_signature" ? (
                        <div className="bg-blue-100 text-blue-800 p-4 rounded-xl border-2 border-blue-300 text-center font-bold flex flex-col items-center gap-2">
                           <CheckCircle2 className="w-10 h-10" />
                           <span className="text-lg">Bidding closed. Pending signatures for RM {selectedBlock.bids.find((b:any)=>b.status==='won')?.bidPrice.toFixed(2)}/kg.</span>
                           <Button size="lg" className="mt-2 w-full rounded-storybook bg-blue-600 hover:bg-blue-700 text-white">Sign Contract ✍️</Button>
                        </div>
                      ) : (
                        <div className="bg-green-100 text-green-800 p-4 rounded-xl border-2 border-green-300 text-center font-bold flex flex-col items-center gap-2">
                           <CheckCircle2 className="w-10 h-10" />
                           <span className="text-lg">Block successfully funded! Bidding in progress.</span>
                           <p className="text-sm mt-1">Current Highest Bid: RM {selectedBlock.bids.length > 0 ? Math.max(...selectedBlock.bids.map((b:any)=>b.bidPrice)).toFixed(2) : "None"}/kg</p>
                        </div>
                      )
                    ) : (
                      selectedBlock.status === "funding" ? (
                        <div className="bg-orange-100 text-orange-800 p-4 rounded-xl border-2 border-orange-300 text-center font-bold flex flex-col items-center gap-2">
                          <CheckCircle2 className="w-10 h-10" />
                          <span className="text-lg">Funding phase in progress. Bidding is not open yet.</span>
                          <p className="text-sm mt-1">Current pledged volume: {(selectedBlock.currentVolume / 1000).toFixed(1)}k / {(selectedBlock.targetVolume / 1000).toFixed(1)}k kg</p>
                        </div>
                      ) : selectedBlock.status === "bidding" ? (
                        <div className="space-y-4">
                          <h4 className="font-handwriting text-2xl font-bold text-destructive flex items-center gap-2">
                            <Gavel className="w-6 h-6"/> Place Your Bid (Highest Wins)
                          </h4>
                          <p className="text-sm text-muted-foreground">If bids match, farmers vote proportionally to volume.</p>
                          <div>
                            <Label className="text-sm font-semibold">Your Ex-Farm Offer (RM/kg)</Label>
                            <Select onValueChange={setBidPrice}>
                               <SelectTrigger className="mt-1"><SelectValue placeholder="RM XX.XX" /></SelectTrigger>
                               <SelectContent>
                                 <SelectItem value="4.30">RM 4.30 / kg</SelectItem>
                                 <SelectItem value="4.35">RM 4.35 / kg</SelectItem>
                                 <SelectItem value="4.40">RM 4.40 / kg</SelectItem>
                                 <SelectItem value="4.45">RM 4.45 / kg</SelectItem>
                                 <SelectItem value="4.50">RM 4.50 / kg</SelectItem>
                                 <SelectItem value="4.55">RM 4.55 / kg</SelectItem>
                                 <SelectItem value="4.60">RM 4.60 / kg</SelectItem>
                               </SelectContent>
                             </Select>
                          </div>
                          <Button onClick={handleBid} size="lg" className="w-full font-bold bg-destructive hover:bg-destructive/90 text-white text-lg rounded-storybook">
                            Confirm Bid 🏷️
                          </Button>
                        </div>
                      ) : (
                         <div className="bg-blue-100 text-blue-800 p-4 rounded-xl border-2 border-blue-300 text-center font-bold flex flex-col items-center gap-2">
                           <CheckCircle2 className="w-10 h-10" />
                           <span className="text-lg">Bidding closed. Pending signatures for RM {selectedBlock.bids.find((b:any)=>b.status==='won')?.bidPrice.toFixed(2)}/kg.</span>
                           {selectedBlock.bids.find((b:any)=>b.status==='won')?.middlemanName === activePersona.name && (
                             <Button size="lg" className="mt-2 w-full rounded-storybook bg-blue-600 hover:bg-blue-700 text-white">Sign Contract ✍️</Button>
                           )}
                        </div>
                      )
                    )}
                  </div>
                </div>
              </div>
          </Card>
        </motion.div>
      )}
      <AlertDialog open={confirmOpen} onOpenChange={setConfirmOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>District mismatch</AlertDialogTitle>
            <AlertDialogDescription>
              {confirmContext?.message || "This action is outside the block's districts. Proceed?"}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                if (confirmContext?.type === "pledge") {
                  submitPledge(true);
                } else if (confirmContext?.type === "bid") {
                  submitBid(true);
                }
                setConfirmContext(null);
                setConfirmOpen(false);
              }}
            >
              Proceed
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default ContractBuilder;
