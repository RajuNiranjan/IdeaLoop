"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bell,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  FileEdit,
  LayoutDashboard,
  Lightbulb,
  PlusCircle,
  Rocket,
  ShieldCheck,
  Sparkles,
  UserCircle,
  Users,
  X,
} from "lucide-react";
import { useDispatch, useSelector } from "react-redux";

import { Button } from "@/components/ui/button";
import { NAVIGATION_ITEMS, type NavItemConfig } from "@/config/navigation.config";
import { usePermissions } from "@/hooks/use-permissions";
import { cn } from "@/lib/utils";
import type { AppDispatch, RootState } from "@/store";
import { setMobileNavOpen, toggleSidebar } from "@/store/slices/ui.slice";

const ICON_MAP: Record<NavItemConfig["iconName"], React.ComponentType<{ className?: string }>> = {
  LayoutDashboard,
  Lightbulb,
  FileEdit,
  PlusCircle,
  Sparkles,
  ClipboardCheck,
  Rocket,
  Bell,
  Users,
  ShieldCheck,
  UserCircle,
};

export function Sidebar() {
  const pathname = usePathname();
  const dispatch = useDispatch<AppDispatch>();
  const { sidebarCollapsed, mobileNavOpen } = useSelector((state: RootState) => state.ui);
  const { can } = usePermissions();

  const visibleItems = NAVIGATION_ITEMS.filter(
    (item) => !item.requiredPermission || can(item.requiredPermission)
  );

  const renderLinks = (collapsed: boolean) => (
    <nav aria-label="Primary navigation" className="flex-1 space-y-1 px-2.5 py-4">
      {visibleItems.map((item) => {
        const Icon = ICON_MAP[item.iconName];
        const isActive =
          item.href === "/ideas"
            ? pathname === "/ideas" ||
              (pathname.startsWith("/ideas/") &&
                pathname !== "/ideas/new" &&
                !pathname.startsWith("/ideas/drafts"))
            : pathname === item.href || pathname.startsWith(`${item.href}/`);

        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={() => dispatch(setMobileNavOpen(false))}
            className={cn(
              "flex items-center gap-3 rounded-full px-3.5 py-2 text-sm font-medium transition-all",
              isActive
                ? "bg-ink text-ink-foreground shadow-xs"
                : "text-muted-foreground hover:bg-secondary hover:text-foreground",
              collapsed && "justify-center px-2"
            )}
            title={collapsed ? item.label : undefined}
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!collapsed ? <span className="truncate">{item.label}</span> : null}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Desktop Compact Rail Sidebar */}
      <aside
        className={cn(
          "hidden border-r border-border/80 bg-card/90 backdrop-blur-sm lg:flex lg:flex-col transition-all duration-200",
          sidebarCollapsed ? "lg:w-16" : "lg:w-60"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-border/80 px-3.5">
          <Link href="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#ff6b3d] to-[#e04414] text-white font-bold shadow-sm">
              IL
            </div>
            {!sidebarCollapsed ? (
              <div className="flex flex-col">
                <span className="text-sm font-bold tracking-tight text-foreground">
                  IdeaLoop AI
                </span>
                <span className="text-[10px] font-medium text-muted-foreground">
                  InnovateX 2026
                </span>
              </div>
            ) : null}
          </Link>
          <Button
            variant="ghost"
            size="icon"
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => dispatch(toggleSidebar())}
            className="h-7 w-7 rounded-full"
          >
            {sidebarCollapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </Button>
        </div>
        {renderLinks(sidebarCollapsed)}
      </aside>

      {/* Mobile Drawer */}
      {mobileNavOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/50"
            onClick={() => dispatch(setMobileNavOpen(false))}
          />
          <aside className="relative z-10 flex w-64 flex-col border-r border-border bg-card shadow-xl">
            <div className="flex h-16 items-center justify-between border-b border-border px-4">
              <Link href="/dashboard" className="flex items-center gap-2.5">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold">
                  IL
                </div>
                <span className="text-sm font-bold text-foreground">IdeaLoop AI</span>
              </Link>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Close mobile menu"
                onClick={() => dispatch(setMobileNavOpen(false))}
              >
                <X className="h-5 w-5" />
              </Button>
            </div>
            {renderLinks(false)}
          </aside>
        </div>
      ) : null}
    </>
  );
}
