"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { useAuth } from "@/hooks/use-auth";

export default function HomePage() {
  const { isInitializing, isAuthenticated } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (isInitializing) return;
    router.replace(isAuthenticated ? "/dashboard" : "/login");
  }, [isAuthenticated, isInitializing, router]);

  return (
    <div className="min-h-screen bg-background p-6">
      <PageLoadingSkeleton />
    </div>
  );
}
