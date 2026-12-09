"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  Bell,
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
} from "lucide-react";
import { useDispatch, useSelector } from "react-redux";

import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { NAVIGATION_ITEMS, type NavItemConfig } from "@/config/navigation.config";
import { usePermissions } from "@/hooks/use-permissions";
import { useTheme } from "@/providers/theme-provider";
import type { AppDispatch, RootState } from "@/store";
import { setCommandPaletteOpen, setGlobalSearchQuery } from "@/store/slices/ui.slice";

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

export function CommandPalette() {
  const router = useRouter();
  const dispatch = useDispatch<AppDispatch>();
  const open = useSelector((state: RootState) => state.ui.commandPaletteOpen);
  const { can } = usePermissions();
  const { theme, toggleTheme } = useTheme();
  const [query, setQuery] = useState("");

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        dispatch(setCommandPaletteOpen(!open));
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [dispatch, open]);

  const permittedItems = useMemo(
    () =>
      NAVIGATION_ITEMS.filter(
        (item) => !item.requiredPermission || can(item.requiredPermission)
      ),
    [can]
  );

  const filteredItems = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return permittedItems;
    return permittedItems.filter(
      (item) =>
        item.label.toLowerCase().includes(q) || item.href.toLowerCase().includes(q)
    );
  }, [permittedItems, query]);

  const navigate = (href: string) => {
    dispatch(setCommandPaletteOpen(false));
    setQuery("");
    router.push(href);
  };

  const searchIdeas = () => {
    const trimmed = query.trim();
    if (!trimmed) return;
    dispatch(setGlobalSearchQuery(trimmed));
    dispatch(setCommandPaletteOpen(false));
    setQuery("");
    router.push(`/ideas?search=${encodeURIComponent(trimmed)}`);
  };

  return (
    <Dialog open={open} onOpenChange={(next) => dispatch(setCommandPaletteOpen(next))}>
      <DialogContent className="max-w-xl gap-0 overflow-hidden p-0">
        <DialogTitle className="sr-only">Command Palette</DialogTitle>
        <div className="flex items-center gap-3 border-b border-border px-4 py-3.5">
          <Sparkles className="h-4 w-4 shrink-0 text-primary" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && query.trim() && filteredItems.length === 0) {
                e.preventDefault();
                searchIdeas();
              }
            }}
            placeholder="Jump to a workspace, or type to search ideas..."
            className="w-full bg-transparent text-sm text-foreground placeholder:text-muted-foreground focus:outline-none"
          />
          <kbd className="hidden rounded-md border border-border bg-secondary px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground sm:inline-block">
            ESC
          </kbd>
        </div>

        <div className="max-h-80 overflow-y-auto p-2">
          {query.trim() ? (
            <button
              type="button"
              onClick={searchIdeas}
              className="mb-2 flex w-full items-center justify-between rounded-2xl border border-primary/25 bg-accent/60 px-3.5 py-2.5 text-left text-sm transition-colors hover:bg-accent cursor-pointer"
            >
              <span className="flex items-center gap-2.5 font-medium text-foreground">
                <Search className="h-4 w-4 text-primary" />
                Search ideas for &ldquo;{query.trim()}&rdquo;
              </span>
              <ArrowRight className="h-4 w-4 text-primary" />
            </button>
          ) : null}

          <p className="px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Navigation
          </p>
          <div className="space-y-0.5">
            {filteredItems.map((item) => {
              const Icon = ICON_MAP[item.iconName];
              return (
                <button
                  key={item.href}
                  type="button"
                  onClick={() => navigate(item.href)}
                  className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-sm text-foreground transition-colors hover:bg-secondary/80 cursor-pointer"
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="h-4 w-4 text-muted-foreground" />
                    {item.label}
                  </span>
                  <span className="font-mono text-[11px] text-muted-foreground">{item.href}</span>
                </button>
              );
            })}
          </div>

          <p className="mt-2 px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Appearance
          </p>
          <button
            type="button"
            onClick={() => {
              toggleTheme();
              dispatch(setCommandPaletteOpen(false));
            }}
            className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-sm text-foreground transition-colors hover:bg-secondary/80 cursor-pointer"
          >
            <span className="flex items-center gap-2.5">
              {theme === "dark" ? (
                <Sun className="h-4 w-4 text-amber-400" />
              ) : (
                <Moon className="h-4 w-4 text-primary" />
              )}
              Switch to {theme === "dark" ? "Light" : "Dark"} Mode
            </span>
            <span className="font-mono text-[11px] text-muted-foreground">Theme</span>
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
