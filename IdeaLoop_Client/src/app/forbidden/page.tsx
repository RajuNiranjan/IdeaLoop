import Link from "next/link";
import { ShieldAlert } from "lucide-react";

import { Button } from "@/components/ui/button";

export default function ForbiddenPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-background px-4 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-amber-100 text-amber-700">
        <ShieldAlert className="h-7 w-7" />
      </div>
      <h1 className="text-2xl font-bold text-foreground">403 – Access Denied</h1>
      <p className="mt-2 max-w-md text-sm text-muted-foreground">
        Your current role does not have permission to access this area. Contact a platform
        administrator if you believe this is an error.
      </p>
      <div className="mt-6 flex items-center gap-3">
        <Button asChild>
          <Link href="/dashboard">Go to Dashboard</Link>
        </Button>
        <Button asChild variant="outline">
          <Link href="/ideas">Browse Ideas</Link>
        </Button>
      </div>
    </div>
  );
}
