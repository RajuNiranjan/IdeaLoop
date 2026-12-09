"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LogOut, Menu, Moon, Search, Sparkles, Sun, UserCircle } from "lucide-react";
import { useDispatch } from "react-redux";

import { RoleBadge } from "@/components/common/status-badge";
import { NotificationBell } from "@/components/notifications/notification-bell";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/hooks/use-auth";
import { useTheme } from "@/providers/theme-provider";
import type { AppDispatch } from "@/store";
import {
  setCommandPaletteOpen,
  setGlobalSearchQuery,
  setMobileNavOpen,
} from "@/store/slices/ui.slice";

export function Header() {
  const { user, logout } = useAuth();
  const dispatch = useDispatch<AppDispatch>();
  const router = useRouter();
  const { theme, toggleTheme } = useTheme();
  const [searchValue, setSearchValue] = useState("");

  const initials =
    user?.full_name
      ?.split(" ")
      .map((part) => part[0])
      .slice(0, 2)
      .join("")
      .toUpperCase() || "IL";

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    dispatch(setGlobalSearchQuery(searchValue.trim()));
    router.push(`/ideas?search=${encodeURIComponent(searchValue.trim())}`);
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-border/70 bg-background/65 px-4 backdrop-blur-xl sm:px-6 lg:px-8">
      <div className="flex flex-1 items-center gap-3">
        <Button
          variant="outline"
          size="icon"
          className="lg:hidden"
          aria-label="Open navigation menu"
          onClick={() => dispatch(setMobileNavOpen(true))}
        >
          <Menu className="h-5 w-5" />
        </Button>

        <Button
          variant="outline"
          size="icon"
          className="h-9 w-9 rounded-full sm:hidden"
          aria-label="Search or open command palette"
          onClick={() => dispatch(setCommandPaletteOpen(true))}
        >
          <Search className="h-4 w-4" />
        </Button>

        <form onSubmit={handleSearchSubmit} className="relative hidden w-full max-w-md sm:block">
          <Sparkles className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-primary" />
          <Input
            type="search"
            value={searchValue}
            onChange={(e) => setSearchValue(e.target.value)}
            placeholder="Search ideas, IDEA codes, or press ⌘K..."
            aria-label="Search ideas"
            className="h-10 rounded-full border-border/80 bg-card/70 pl-10 pr-14 text-sm shadow-xs"
          />
          <button
            type="button"
            onClick={() => dispatch(setCommandPaletteOpen(true))}
            aria-label="Open command palette"
            className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-full border border-border bg-secondary/80 px-2 py-0.5 font-mono text-[10px] font-medium text-muted-foreground transition-colors hover:text-foreground cursor-pointer"
          >
            ⌘K
          </button>
        </form>
      </div>

      <div className="flex items-center gap-2 sm:gap-2.5">
        <Button
          variant="outline"
          size="icon"
          onClick={toggleTheme}
          aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
          className="h-9 w-9 rounded-full"
        >
          {theme === "dark" ? (
            <Sun className="h-4 w-4 text-amber-400" />
          ) : (
            <Moon className="h-4 w-4 text-primary" />
          )}
        </Button>

        <NotificationBell />

        {user ? (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button
                type="button"
                className="flex items-center gap-2.5 rounded-full border border-border/70 bg-card/70 py-1 pl-1.5 pr-3 text-left backdrop-blur-md transition-all hover:border-primary/30 hover:bg-secondary/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring cursor-pointer"
              >
                <Avatar className="h-7 w-7">
                  <AvatarImage src={user.profile_picture ?? undefined} alt={user.full_name} />
                  <AvatarFallback className="bg-primary/15 text-[11px] font-semibold text-primary">
                    {initials}
                  </AvatarFallback>
                </Avatar>
                <div className="hidden flex-col md:flex">
                  <span className="text-xs font-semibold leading-tight text-foreground">
                    {user.full_name}
                  </span>
                </div>
                <div className="hidden sm:block">
                  <RoleBadge role={user.role} />
                </div>
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-60">
              <DropdownMenuLabel>
                <div className="flex flex-col space-y-1">
                  <span className="text-xs font-semibold text-foreground">{user.full_name}</span>
                  <span className="text-[11px] font-normal text-muted-foreground">
                    {user.email}
                  </span>
                </div>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem asChild>
                <Link href="/profile">
                  <UserCircle className="h-4 w-4" />
                  Profile & Security
                </Link>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                onClick={() => logout()}
                className="text-destructive focus:text-destructive"
              >
                <LogOut className="h-4 w-4" />
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        ) : null}
      </div>
    </header>
  );
}
