import React from "react";
import { SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { AppSidebar } from "./AppSidebar";
import { PersonaSwitcher } from "./PersonaSwitcher";
import { ChickenMascot } from "./KampungIllustrations";

export const AppLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <SidebarProvider>
      <div className="min-h-screen flex w-full">
        <AppSidebar />
        <div className="flex-1 flex flex-col min-w-0">
          {/* Top Bar */}
          <header className="flex items-center gap-3 border-b-2 border-foreground px-4 py-3 bg-card/80 backdrop-blur-sm sticky top-0 z-30">
            <SidebarTrigger className="shrink-0" />
            <div className="flex items-center gap-2 shrink-0">
              <ChickenMascot className="w-8 h-8" />
              <h1 className="font-handwriting text-xl font-bold hidden sm:block">Kampung Heroes</h1>
            </div>
            <div className="flex-1 overflow-x-auto">
              <PersonaSwitcher />
            </div>
          </header>
          {/* Main Content */}
          <main className="flex-1 p-4 md:p-6 overflow-auto">
            {children}
          </main>
        </div>
      </div>
    </SidebarProvider>
  );
};
