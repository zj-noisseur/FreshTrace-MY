import { LayoutDashboard, TrendingUp, FileText, Users, ScrollText } from "lucide-react";
import { NavLink } from "@/components/NavLink";
import { useLocation } from "react-router-dom";
import { ChickenMascot } from "./KampungIllustrations";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar";

const items = [
  { title: "Dashboard", url: "/", icon: LayoutDashboard },
  { title: "Market Insights", url: "/market", icon: TrendingUp },
  { title: "Contract Builder", url: "/contract", icon: FileText },
  { title: "Cooperative Friends", url: "/cooperative", icon: Users },
  { title: "My Contracts", url: "/my-contracts", icon: ScrollText },
];

export function AppSidebar() {
  const { state } = useSidebar();
  const collapsed = state === "collapsed";
  const location = useLocation();

  return (
    <Sidebar collapsible="icon" className="border-r-2 border-foreground">
      <SidebarContent className="pt-4">
        {!collapsed && (
          <div className="flex flex-col items-center px-4 pb-4">
            <ChickenMascot className="w-16 h-16" mood="happy" />
            <h2 className="font-handwriting text-xl font-bold mt-1">AgriChain</h2>
          </div>
        )}
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              {items.map((item) => (
                <SidebarMenuItem key={item.title}>
                  <SidebarMenuButton asChild>
                    <NavLink
                      to={item.url}
                      end={item.url === "/"}
                      className="hover:bg-primary/10 rounded-storybook px-3 py-2"
                      activeClassName="bg-primary/15 text-primary font-semibold"
                    >
                      <item.icon className="mr-2 h-5 w-5" />
                      {!collapsed && <span className="font-body font-semibold">{item.title}</span>}
                    </NavLink>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
    </Sidebar>
  );
}
