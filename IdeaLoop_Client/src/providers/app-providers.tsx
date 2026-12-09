"use client";

import { Toaster } from "sonner";

import { AuthInitializer } from "@/providers/auth-provider";
import { QueryProvider } from "@/providers/query-provider";
import { ThemeProvider } from "@/providers/theme-provider";
import { StoreProvider } from "@/store/provider";

export function AppProviders({ children }: { children: React.ReactNode }) {
  return (
    <StoreProvider>
      <QueryProvider>
        <ThemeProvider>
          <AuthInitializer>
            {children}
            <Toaster position="top-right" richColors closeButton />
          </AuthInitializer>
        </ThemeProvider>
      </QueryProvider>
    </StoreProvider>
  );
}
