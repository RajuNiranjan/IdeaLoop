"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bell,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  FileEdit,
  LayoutDashboard,
  Lightbulb,
  Moon,
  PlusCircle,
  Rocket,
  Search,
  ShieldCheck,
  Sparkles,
  Sun,
  UserCircle,
  Users,
  X,
} from "lucide-react";
import { useDispatch, useSelector } from "react-redux";

import { BrandLogo } from "@/components/brand/brand-logo";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { NAVIGATION_ITEMS, type NavItemConfig } from "@/config/navigation.config";
import { useCurrentUser } from "@/hooks/use-current-user";
import { usePermissions } from "@/hooks/use-permissions";
import { cn } from "@/lib/utils";
import { useTheme } from "@/providers/theme-provider";
import type { AppDispatch, RootState } from "@/store";
import {
  setCommandPaletteOpen,
  setMobileNavOpen,
  toggleSidebar,
} from "@/store/slices/ui.slice";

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

const GENERAL_HREFS = new Set(["/dashboard", "/notifications"]);
const IDEA_TREE_HREFS = new Set(["/ideas", "/ideas/drafts", "/ideas/new"]);
const PIPELINE_HREFS = new Set(["/evaluations", "/reviews", "/implementations"]);
const ADMIN_HREFS = new Set(["/users", "/admin", "/profile"]);

export function Sidebar() {
  const pathname = usePathname();
  const dispatch = useDispatch<AppDispatch>();
  const { sidebarCollapsed, mobileNavOpen } = useSelector((state: RootState) => state.ui);
  const { can } = usePermissions();
  const { user } = useCurrentUser();
  const { theme, toggleTheme } = useTheme();
  const [ideasExpanded, setIdeasExpanded] = useState(true);

  const visibleItems = NAVIGATION_ITEMS.filter(
    (item) => !item.requiredPermission || can(item.requiredPermission)
  );

  const isRouteActive = (href: string) =>
    href === "/ideas"
      ? pathname === "/ideas" ||
        (pathname.startsWith("/ideas/") &&
          pathname !== "/ideas/new" &&
          !pathname.startsWith("/ideas/drafts"))
      : pathname === href || pathname.startsWith(`${href}/`);

  const generalItems = visibleItems.filter((i) => GENERAL_HREFS.has(i.href));
  const ideaTreeItems = visibleItems.filter((i) => IDEA_TREE_HREFS.has(i.href));
  const pipelineItems = visibleItems.filter((i) => PIPELINE_HREFS.has(i.href));
  const adminItems = visibleItems.filter((i) => ADMIN_HREFS.has(i.href));

  const initials =
    user?.full_name
      ?.split(" ")
      .map((part) => part[0])
      .slice(0, 2)
      .join("")
      .toUpperCase() || "IL";

  const renderNavLink = (item: NavItemConfig, collapsed: boolean, nested = false) => {
    const Icon = ICON_MAP[item.iconName];
    const active = isRouteActive(item.href);

    return (
      <Link
        key={item.href}
        href={item.href}
        onClick={() => dispatch(setMobileNavOpen(false))}
        title={collapsed ? item.label : undefined}
        className={cn(
          "group flex items-center gap-3 rounded-full px-3.5 py-2 text-[13px] font-medium transition-all duration-200",
          active
            ? "nav-pill-active text-foreground shadow-xs"
            : "text-muted-foreground hover:bg-secondary/75 hover:text-foreground",
          nested && !collapsed && "py-1.5 pl-3 text-[12.5px]",
          collapsed && "justify-center px-2"
        )}
      >
        <Icon
          className={cn(
            "h-4 w-4 shrink-0 transition-colors",
            active ? "text-primary" : "text-muted-foreground group-hover:text-foreground"
          )}
        />
        {!collapsed ? <span className="truncate">{item.label}</span> : null}
      </Link>
    );
  };

  const renderSidebarBody = (collapsed: boolean) => (
    <div className="flex flex-1 flex-col overflow-y-auto px-3 py-4">
      {/* Quick Search / Command Palette Trigger */}
      <button
        type="button"
        onClick={() => {
          dispatch(setMobileNavOpen(false));
          dispatch(setCommandPaletteOpen(true));
        }}
        title={collapsed ? "Search (⌘K)" : undefined}
        className={cn(
          "mb-4 flex items-center gap-2.5 rounded-2xl border border-border bg-secondary/50 px-3 py-2 text-xs text-muted-foreground transition-all hover:border-primary/30 hover:bg-secondary hover:text-foreground cursor-pointer",
          collapsed && "justify-center px-2"
        )}
      >
        <Search className="h-3.5 w-3.5 shrink-0" />
        {!collapsed ? (
          <>
            <span className="flex-1 text-left">Search...</span>
            <kbd className="rounded-md border border-border bg-card px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
              ⌘K
            </kbd>
          </>
        ) : null}
      </button>

      <nav aria-label="Primary navigation" className="flex-1 space-y-5">
        {/* General */}
        {generalItems.length > 0 ? (
          <div className="space-y-1">
            {!collapsed ? (
              <p className="px-3 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground/80">
                General
              </p>
            ) : null}
            <div className="space-y-1">
              {generalItems.map((item) => renderNavLink(item, collapsed))}
            </div>
          </div>
        ) : null}

        {/* Innovation / Ideas Tree */}
        {ideaTreeItems.length > 0 || pipelineItems.length > 0 ? (
          <div className="space-y-1">
            {!collapsed ? (
              <p className="px-3 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground/80">
                Innovation
              </p>
            ) : null}

            {ideaTreeItems.length > 0 ? (
              collapsed ? (
                <div className="space-y-1">
                  {ideaTreeItems.map((item) => renderNavLink(item, true))}
                </div>
              ) : (
                <div>
                  <button
                    type="button"
                    onClick={() => setIdeasExpanded((prev) => !prev)}
                    className="flex w-full items-center justify-between rounded-full px-3.5 py-2 text-[13px] font-medium text-muted-foreground transition-colors hover:bg-secondary/60 hover:text-foreground cursor-pointer"
                  >
                    <span className="flex items-center gap-3">
                      <Lightbulb className="h-4 w-4 shrink-0" />
                      <span>Ideas</span>
                    </span>
                    <span className="flex items-center gap-1.5">
                      <span className="rounded-md bg-secondary px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                        {ideaTreeItems.length}
                      </span>
                      <ChevronDown
                        className={cn(
                          "h-3.5 w-3.5 transition-transform duration-200",
                          !ideasExpanded && "-rotate-90"
                        )}
                      />
                    </span>
                  </button>
                  {ideasExpanded ? (
                    <div className="ml-5 mt-1 space-y-0.5 border-l border-border/80 pl-2.5">
                      {ideaTreeItems.map((item) => renderNavLink(item, false, true))}
                    </div>
                  ) : null}
                </div>
              )
            ) : null}

            <div className="space-y-1">
              {pipelineItems.map((item) => renderNavLink(item, collapsed))}
            </div>
          </div>
        ) : null}

        {/* Governance & Workspace */}
        {adminItems.length > 0 ? (
          <div className="space-y-1">
            {!collapsed ? (
              <p className="px-3 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground/80">
                Workspace
              </p>
            ) : null}
            <div className="space-y-1">
              {adminItems.map((item) => renderNavLink(item, collapsed))}
            </div>
          </div>
        ) : null}
      </nav>

      {/* Bottom Pinned Controls: Theme Switcher + User Profile Card */}
      <div className="mt-4 space-y-2.5 border-t border-border/70 pt-3.5">
        <button
          type="button"
          onClick={toggleTheme}
          title={collapsed ? `Switch to ${theme === "dark" ? "Light" : "Dark"} mode` : undefined}
          className={cn(
            "flex w-full items-center gap-2.5 rounded-full border border-border bg-secondary/40 px-3 py-2 text-xs font-medium text-muted-foreground transition-all hover:bg-secondary hover:text-foreground cursor-pointer",
            collapsed && "justify-center px-2"
          )}
        >
          {theme === "dark" ? (
            <Sun className="h-4 w-4 shrink-0 text-amber-400" />
          ) : (
            <Moon className="h-4 w-4 shrink-0 text-primary" />
          )}
          {!collapsed ? (
            <span className="flex-1 text-left">
              {theme === "dark" ? "Obsidian Dark" : "Atmospheric Light"}
            </span>
          ) : null}
        </button>

        {user ? (
          <Link
            href="/profile"
            onClick={() => dispatch(setMobileNavOpen(false))}
            className={cn(
              "flex items-center gap-2.5 rounded-2xl border border-border bg-card/70 p-2 transition-all hover:border-primary/30 hover:bg-secondary/60",
              collapsed && "justify-center p-1.5"
            )}
          >
            <Avatar className="h-8 w-8 shrink-0">
              <AvatarImage src={user.profile_picture ?? undefined} alt={user.full_name} />
              <AvatarFallback className="bg-primary/15 text-xs font-semibold text-primary">
                {initials}
              </AvatarFallback>
            </Avatar>
            {!collapsed ? (
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-semibold text-foreground">
                  {user.full_name}
                </p>
                <p className="truncate text-[10px] text-muted-foreground">{user.email}</p>
              </div>
            ) : null}
          </Link>
        ) : null}
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Collapsible Glass Sidebar */}
      <aside
        className={cn(
          "surface-glass sticky top-0 hidden h-screen shrink-0 border-y-0 border-l-0 transition-all duration-200 lg:flex lg:flex-col",
          sidebarCollapsed ? "lg:w-[74px]" : "lg:w-64"
        )}
      >
        <div
          className={cn(
            "flex h-16 items-center border-b border-border/70 px-3.5",
            sidebarCollapsed ? "justify-center" : "justify-between"
          )}
        >
          <Link href="/dashboard" className="overflow-hidden">
            <BrandLogo collapsed={sidebarCollapsed} size="sm" />
          </Link>
          {!sidebarCollapsed ? (
            <Button
              variant="ghost"
              size="icon"
              aria-label="Collapse sidebar"
              onClick={() => dispatch(toggleSidebar())}
              className="h-7 w-7 rounded-full"
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
          ) : null}
        </div>
        {sidebarCollapsed ? (
          <div className="flex justify-center pt-2">
            <Button
              variant="ghost"
              size="icon"
              aria-label="Expand sidebar"
              onClick={() => dispatch(toggleSidebar())}
              className="h-7 w-7 rounded-full"
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        ) : null}
        {renderSidebarBody(sidebarCollapsed)}
      </aside>

      {/* Mobile Drawer */}
      {mobileNavOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={() => dispatch(setMobileNavOpen(false))}
          />
          <aside className="surface-glass relative z-10 flex w-72 flex-col border-y-0 border-l-0 shadow-2xl">
            <div className="flex h-16 items-center justify-between border-b border-border/70 px-4">
              <Link href="/dashboard" onClick={() => dispatch(setMobileNavOpen(false))}>
                <BrandLogo size="sm" />
              </Link>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Close mobile menu"
                onClick={() => dispatch(setMobileNavOpen(false))}
                className="rounded-full"
              >
                <X className="h-5 w-5" />
              </Button>
            </div>
            {renderSidebarBody(false)}
          </aside>
        </div>
      ) : null}
    </>
  );
}
