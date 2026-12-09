import Link from "next/link";
import { ShieldAlert } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export default function ForbiddenPage() {
  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <Card variant="aura" className="w-full max-w-md text-center">
        <CardContent className="flex flex-col items-center p-8">
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-500/15 text-amber-600 dark:text-amber-300">
            <ShieldAlert className="h-7 w-7" />
          </div>
          <h1 className="font-display text-2xl font-bold text-foreground">403 – Access Denied</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Your current role does not have permission to access this area. Contact a platform
            administrator if you believe this is an error.
          </p>
          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <Button asChild>
              <Link href="/dashboard">Go to Dashboard</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/ideas">Browse Ideas</Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
