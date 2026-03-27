import React, { useRef, useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { usePersona } from "@/lib/PersonaContext";
import { useToast } from "@/components/ui/use-toast";

const API_BASE_URL = import.meta.env.VITE_API_URL || "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io";

const SignContract = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { activePersona } = usePersona();
  const { toast } = useToast();
  
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [contractData, setContractData] = useState<any>(null);
  
  // Decide which party we are signing as based on persona role
  const signingParty = activePersona.role === "farmer" ? "seller" : "buyer";

  useEffect(() => {
    const fetchContract = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/contracts/${id}`);
        if (res.ok) {
          const data = await res.json();
          setContractData(data);
        } else {
          toast({ title: "Contract not found", variant: "destructive" });
        }
      } catch (err) {
        console.error(err);
      }
    };
    if (id) fetchContract();
  }, [id, toast]);

  const startDrawing = (e: React.MouseEvent | React.TouchEvent) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    
    // Get proper coordinates
    const rect = canvas.getBoundingClientRect();
    const clientX = ('touches' in e) ? e.touches[0].clientX : (e as React.MouseEvent).clientX;
    const clientY = ('touches' in e) ? e.touches[0].clientY : (e as React.MouseEvent).clientY;
    
    ctx.beginPath();
    ctx.moveTo(clientX - rect.left, clientY - rect.top);
    setIsDrawing(true);
  };

  const draw = (e: React.MouseEvent | React.TouchEvent) => {
    if (!isDrawing) return;
    
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    
    const rect = canvas.getBoundingClientRect();
    const clientX = ('touches' in e) ? e.touches[0].clientX : (e as React.MouseEvent).clientX;
    const clientY = ('touches' in e) ? e.touches[0].clientY : (e as React.MouseEvent).clientY;
    
    ctx.lineTo(clientX - rect.left, clientY - rect.top);
    ctx.stroke();
  };

  const endDrawing = () => {
    setIsDrawing(false);
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (canvas) {
      const ctx = canvas.getContext("2d");
      ctx?.clearRect(0, 0, canvas.width, canvas.height);
    }
  };

  const saveSignature = async () => {
    if (!canvasRef.current || !id) return;
    
    // Convert signature to base64 image data
    const dataURL = canvasRef.current.toDataURL("image/png");
    
    try {
      const res = await fetch(`${API_BASE_URL}/api/contracts/${id}/sign`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          signature_data: dataURL,
          party: signingParty
        })
      });

      if (res.ok) {
        toast({ title: "Contract signed successfully! ✅" });
        navigate("/my-contracts");
      } else {
        throw new Error("Failed to submit signature");
      }
    } catch (err) {
      console.error(err);
      toast({ title: "Error signing contract", variant: "destructive" });
    }
  };

  if (!contractData) {
    return <div className="text-center p-10">Loading contract...</div>;
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="font-handwriting text-3xl md:text-4xl font-bold">Sign Contract ✍️</h1>
        <p className="text-muted-foreground mt-2">Securely provide your digital signature below.</p>
      </motion.div>
      
      <div className="bg-card p-6 border-2 border-foreground rounded-storybook shadow-sticker">
        <div className="grid grid-cols-2 gap-4 text-sm mb-6 pb-4 border-b-2 border-dashed">
            <p><strong>Contract ID:</strong> {id}</p>
            <p><strong>Status:</strong> {contractData.status}</p>
            <p><strong>Seller:</strong> {contractData.seller_name}</p>
            <p><strong>Buyer:</strong> {contractData.buyer_name}</p>
            <p><strong>Quantity:</strong> {contractData.qty} kg</p>
            <p><strong>Total Value:</strong> RM {(contractData.qty * contractData.price).toLocaleString()}</p>
        </div>

        <h3 className="font-handwriting text-xl mb-4">Please sign here ({signingParty}):</h3>
        <div className="border-4 border-primary rounded-xl overflow-hidden bg-white shadow-inner mx-auto" style={{ width: "100%", maxWidth: "500px", height: "250px" }}>
            <canvas
              ref={canvasRef}
              width={500}
              height={250}
              className="w-full h-full cursor-crosshair touch-none"
              onMouseDown={startDrawing}
              onMouseMove={draw}
              onMouseUp={endDrawing}
              onMouseOut={endDrawing}
              onTouchStart={startDrawing}
              onTouchMove={draw}
              onTouchEnd={endDrawing}
            />
        </div>

        <div className="flex justify-between mt-6 max-w-[500px] mx-auto gap-4">
            <Button variant="outline" onClick={clearCanvas} className="w-1/2 rounded-storybook border-2">
              Clear 🗑️
            </Button>
            <Button onClick={saveSignature} className="w-1/2 rounded-storybook border-2 font-bold bg-green-600 hover:bg-green-700 text-white">
              Confirm Signature ✅
            </Button>
        </div>
      </div>
    </div>
  );
};

export default SignContract;
