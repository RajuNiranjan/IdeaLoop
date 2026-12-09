"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LogOut, Menu, Search, UserCircle } from "lucide-react";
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
import type { AppDispatch } from "@/store";
import { setGlobalSearchQuery, setMobileNavOpen } from "@/store/slices/ui.slice";

export function Header() {
  const { user, logout } = useAuth();
  const dispatch = useDispatch<AppDispatch>();
  const router = useRouter();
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
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-border bg-card/95 px-4 backdrop-blur-xs sm:px-6">
      <div className="flex flex-1 items-center gap-3">
        <Button
          variant="ghost"
          size="icon"
          className="lg:hidden"
          aria-label="Open navigation menu"
          onClick={() => dispatch(setMobileNavOpen(true))}
        >
          <Menu className="h-5 w-5" />
        </Button>
        <form onSubmit={handleSearchSubmit} className="relative hidden w-full max-w-md sm:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            type="search"
            value={searchValue}
            onChange={(e) => setSearchValue(e.target.value)}
            placeholder="Search ideas by title, description, or IDEA code..."
            aria-label="Search ideas"
            className="pl-9"
          />
        </form>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <NotificationBell />

        {user ? (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button
                type="button"
                className="flex items-center gap-2.5 rounded-lg border border-transparent px-2 py-1 text-left transition-colors hover:bg-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring cursor-pointer"
              >
                <Avatar className="h-8 w-8">
                  <AvatarImage src={user.profile_picture ?? undefined} alt={user.full_name} />
                  <AvatarFallback>{initials}</AvatarFallback>
                </Avatar>
                <div className="hidden flex-col md:flex">
                  <span className="text-xs font-semibold leading-tight text-foreground">
                    {user.full_name}
                  </span>
                  <span className="text-[11px] text-muted-foreground">{user.email}</span>
                </div>
                <div className="hidden sm:block">
                  <RoleBadge role={user.role} />
                </div>
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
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
