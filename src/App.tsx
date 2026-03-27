import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import { PersonaProvider } from "@/lib/PersonaContext";
import { AppLayout } from "@/components/AppLayout";
import Dashboard from "./pages/Dashboard";
import MarketInsights from "./pages/MarketInsights";
import ContractBuilder from "./pages/ContractBuilder";
import CooperativeMatches from "./pages/CooperativeMatches";
import MyContracts from "./pages/MyContracts";
import SignContract from "./pages/SignContract";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <PersonaProvider>
        <Toaster />
        <Sonner />
        <BrowserRouter>
          <AppLayout>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/market" element={<MarketInsights />} />
              <Route path="/contract" element={<ContractBuilder />} />
              <Route path="/sign-contract/:id" element={<SignContract />} />
              <Route path="/cooperative" element={<CooperativeMatches />} />
              <Route path="/my-contracts" element={<MyContracts />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </AppLayout>
        </BrowserRouter>
      </PersonaProvider>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
