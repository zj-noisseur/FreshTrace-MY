import { useState, useMemo, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import { MapPin, Filter } from "lucide-react";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import Map, { Marker, NavigationControl, Source, Layer, type FillLayer, type LineLayer, type MapRef } from "react-map-gl";
import "mapbox-gl/dist/mapbox-gl.css";
import farmsData from "@/data/farms.json";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_API_KEY || import.meta.env.MAPBOX_API_KEY;

const districtFillLayer: FillLayer = {
  id: "district-fill-selected",
  type: "fill",
  paint: {
    "fill-color": "#f97316",
    "fill-opacity": 0.18,
  },
};

const districtLineLayer: LineLayer = {
  id: "district-line-selected",
  type: "line",
  paint: {
    "line-color": "#ea580c",
    "line-width": 2,
  },
};

const toCoordinatePairs = (geometry: any): number[][] => {
  if (!geometry || !geometry.coordinates) return [];

  const walk = (coords: any): number[][] => {
    if (!Array.isArray(coords)) return [];
    if (typeof coords[0] === "number" && typeof coords[1] === "number") {
      return [[coords[0], coords[1]]];
    }
    return coords.flatMap((c: any) => walk(c));
  };

  return walk(geometry.coordinates);
};

const getDistrictName = (feature: any): string => {
  const props = feature?.properties || {};
  return props.name || props.NAME || props.district || props.DISTRICT || "";
};

export default function CooperativeMatches() {
  const [filterMode, setFilterMode] = useState<"district" | "mukim">("district");
  const [selectedDistrict, setSelectedDistrict] = useState<string>("All");
  const [selectedMukim, setSelectedMukim] = useState<string>("All");
  const [districtGeoJson, setDistrictGeoJson] = useState<any>(null);
  const mapRef = useRef<MapRef | null>(null);

  // Get unique Districts, handle missing or "Not Found"
  const districts = useMemo(() => {
    const list = new Set<string>();
    farmsData.forEach((f: any) => {
      if (f.District && f.District !== "Not Found") list.add(f.District);
    });
    return Array.from(list).sort();
  }, []);

  const mukims = useMemo(() => {
    const list = new Set<string>();
    farmsData.forEach((f: any) => {
      if (f.Mukim && f.Mukim !== "Not Found") list.add(f.Mukim);
    });
    return Array.from(list).sort();
  }, []);

  const filteredFarms = useMemo(() => {
    const withCoordinates = farmsData.filter((f: any) => f.Latitude && f.Longitude);
    if (filterMode === "district") {
      if (selectedDistrict === "All") return withCoordinates;
      return withCoordinates.filter((f: any) => f.District === selectedDistrict);
    }

    if (selectedMukim === "All") return withCoordinates;
    return withCoordinates.filter((f: any) => f.Mukim === selectedMukim);
  }, [filterMode, selectedDistrict, selectedMukim]);

  const initialView = useMemo(() => {
    if (filteredFarms.length > 0) {
      return {
        longitude: filteredFarms[0].Longitude as number,
        latitude: filteredFarms[0].Latitude as number,
        zoom: filterMode === "district" && selectedDistrict !== "All" ? 9.5 : 7.5
      };
    }
    return { longitude: 101.0, latitude: 4.8, zoom: 8 };
  }, [filterMode, selectedDistrict, filteredFarms]);

  useEffect(() => {
    const loadDistrictGeoJson = async () => {
      try {
        const res = await fetch("/malaysia.district.geojson");
        const json = await res.json();
        setDistrictGeoJson(json);
      } catch {
        setDistrictGeoJson(null);
      }
    };
    loadDistrictGeoJson();
  }, []);

  useEffect(() => {
    if (!mapRef.current) return;

    if (filterMode === "district" && selectedDistrict === "All") {
      mapRef.current.flyTo({ center: [101.0, 4.8], zoom: 7.5, duration: 900 });
      return;
    }

    if (filterMode === "mukim") {
      if (!filteredFarms.length) return;

      let minLng = Number(filteredFarms[0].Longitude);
      let minLat = Number(filteredFarms[0].Latitude);
      let maxLng = Number(filteredFarms[0].Longitude);
      let maxLat = Number(filteredFarms[0].Latitude);

      filteredFarms.forEach((farm: any) => {
        const lng = Number(farm.Longitude);
        const lat = Number(farm.Latitude);
        minLng = Math.min(minLng, lng);
        minLat = Math.min(minLat, lat);
        maxLng = Math.max(maxLng, lng);
        maxLat = Math.max(maxLat, lat);
      });

      mapRef.current.fitBounds(
        [
          [minLng, minLat],
          [maxLng, maxLat],
        ],
        { padding: 60, duration: 900 }
      );
      return;
    }

    if (!districtGeoJson?.features?.length) return;

    const matched = districtGeoJson.features.find((feature: any) => {
      const districtName = getDistrictName(feature);
      return districtName.toLowerCase() === selectedDistrict.toLowerCase();
    });

    if (!matched) return;

    const points = toCoordinatePairs(matched.geometry);
    if (!points.length) return;

    let minLng = points[0][0];
    let minLat = points[0][1];
    let maxLng = points[0][0];
    let maxLat = points[0][1];

    points.forEach(([lng, lat]) => {
      minLng = Math.min(minLng, lng);
      minLat = Math.min(minLat, lat);
      maxLng = Math.max(maxLng, lng);
      maxLat = Math.max(maxLat, lat);
    });

    mapRef.current.fitBounds(
      [
        [minLng, minLat],
        [maxLng, maxLat],
      ],
      { padding: 40, duration: 900 }
    );
  }, [filterMode, selectedDistrict, districtGeoJson, filteredFarms]);

  return (
    <div className="max-w-6xl mx-auto space-y-6 pb-20">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="font-handwriting text-3xl md:text-4xl font-bold">State Farms Directory 🧑‍🌾</h1>
          <p className="text-muted-foreground text-lg mt-1">Explore all registered farms using District or Mukim filtering</p>
        </div>
        
        <div className="bg-card p-3 rounded-lg border-2 border-foreground/30 shadow-sm w-full md:w-auto space-y-3">
          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-muted-foreground shrink-0" />
            <Tabs value={filterMode} onValueChange={(v) => setFilterMode(v as "district" | "mukim")} className="w-full">
              <TabsList className="grid grid-cols-2 w-full">
                <TabsTrigger value="district">District</TabsTrigger>
                <TabsTrigger value="mukim">Mukim</TabsTrigger>
              </TabsList>
            </Tabs>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            <Select value={selectedDistrict} onValueChange={setSelectedDistrict} disabled={filterMode !== "district"}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Filter by District..." />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="All">All Districts</SelectItem>
                {districts.map((district) => (
                  <SelectItem key={district} value={district}>{district}</SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select value={selectedMukim} onValueChange={setSelectedMukim} disabled={filterMode !== "mukim"}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Filter by Mukim..." />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="All">All Mukim</SelectItem>
                {mukims.map((mukim) => (
                  <SelectItem key={mukim} value={mukim}>{mukim}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
      </motion.div>

      {/* Mapbox Map */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="rounded-storybook border-2 border-foreground bg-card shadow-sticker overflow-hidden h-[450px] relative"
      >
        {MAPBOX_TOKEN ? (
          <Map
            ref={mapRef}
            initialViewState={initialView}
            mapboxAccessToken={MAPBOX_TOKEN}
            mapStyle="mapbox://styles/mapbox/outdoors-v12"
          >
            <NavigationControl position="bottom-right" />
            {districtGeoJson && filterMode === "district" && selectedDistrict !== "All" && (
              <Source id="district-source" type="geojson" data={districtGeoJson}>
                <Layer
                  {...districtFillLayer}
                  filter={["==", ["downcase", ["coalesce", ["get", "name"], ["get", "NAME"], ["get", "district"], ["get", "DISTRICT"], ""]], selectedDistrict.toLowerCase()]}
                />
                <Layer
                  {...districtLineLayer}
                  filter={["==", ["downcase", ["coalesce", ["get", "name"], ["get", "NAME"], ["get", "district"], ["get", "DISTRICT"], ""]], selectedDistrict.toLowerCase()]}
                />
              </Source>
            )}
            {filteredFarms.map((farm: any, i: number) => (
              <Marker
                key={`farm-${i}`}
                longitude={farm.Longitude}
                latitude={farm.Latitude}
                anchor="bottom"
              >
                <div className="group relative cursor-pointer">
                  <div className="pointer-events-none absolute bottom-9 left-1/2 z-20 hidden min-w-[220px] -translate-x-1/2 rounded-lg border-2 border-foreground/20 bg-card p-2 text-xs shadow-sticker group-hover:block">
                    <p className="font-bold leading-tight">{farm["Farm Name"]}</p>
                    <p className="text-muted-foreground mt-1">{farm["Farm Type"]}</p>
                    <p className="mt-1">District: {farm.District || "-"}</p>
                    <p>Mukim: {farm.Mukim && farm.Mukim !== "Not Found" ? farm.Mukim : "-"}</p>
                  </div>
                  <div className="text-2xl drop-shadow-md transition-transform group-hover:scale-125 group-hover:-translate-y-2">
                    {farm["Farm Type"]?.toLowerCase().includes("telur") ? "🥚" : farm["Farm Type"]?.toLowerCase().includes("kampung") ? "🐓" : "🐔"}
                  </div>
                </div>
              </Marker>
            ))}
          </Map>
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center bg-secondary/30 p-6 text-center">
             <MapPin className="w-12 h-12 text-muted-foreground mb-4 opacity-50" />
             <p className="text-lg font-semibold">Mapbox Key Required</p>
             <p className="text-sm text-muted-foreground max-w-sm mt-2">Please set VITE_MAPBOX_API_KEY in your environment variables to view the interactive map.</p>
          </div>
        )}
      </motion.div>

      <div className="flex justify-between items-center mt-8 mb-4">
        <h2 className="font-handwriting text-2xl font-bold">Registered Farmers ({filteredFarms.length})</h2>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {filteredFarms.map((farm: any, i: number) => (
          <motion.div
            key={`card-${i}`}
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: (i % 10) * 0.05 }}
          >
            <Card className="rounded-storybook border-2 border-foreground/30 shadow-sm hover:shadow-sticker transition-all hover:-translate-y-1 h-full flex flex-col pt-2">
              <CardHeader className="pb-3 px-5">
                <div className="flex justify-between items-start gap-3">
                  <CardTitle className="text-[1.1rem] font-bold leading-snug">{farm["Farm Name"]}</CardTitle>
                  <Badge variant="outline" className={`shrink-0 border-2 ${farm["Farm Type"]?.toLowerCase().includes("kampung") ? "bg-amber-100 text-amber-800 border-amber-300" : farm["Farm Type"]?.toLowerCase().includes("telur") ? "bg-blue-100 text-blue-800 border-blue-300" : "bg-red-100 text-red-800 border-red-300"}`}>
                    {farm["Farm Type"]}
                  </Badge>
                </div>
                <p className="text-xs text-muted-foreground mb-1 line-clamp-2 mt-2" title={farm["Location"]}>{farm["Location"]}</p>
              </CardHeader>
              <CardContent className="px-5 pb-5 pt-0 mt-auto">
                <div className="space-y-2 text-sm pt-4 border-t-2 border-dashed border-foreground/10">
                  <div className="flex items-center gap-2">
                     <MapPin className="w-4 h-4 text-primary shrink-0" />
                     <span className="font-medium truncate">{farm.District}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="truncate">Mukim: <span className="font-medium">{farm.Mukim && farm.Mukim !== "Not Found" ? farm.Mukim : "-"}</span></span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      {filteredFarms.length === 0 && (
         <div className="text-center p-12 bg-card rounded-storybook border-2 border-dashed border-foreground/30">
            <p className="text-lg font-bold">No farms found</p>
          <p className="text-muted-foreground">Try selecting a different District or Mukim from the filters above.</p>
         </div>
      )}
    </div>
  );
}
