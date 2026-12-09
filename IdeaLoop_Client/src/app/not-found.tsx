import Link from "next/link";
import { FileQuestion } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <Card variant="aura" className="w-full max-w-md text-center">
        <CardContent className="flex flex-col items-center p-8">
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-secondary text-muted-foreground">
            <FileQuestion className="h-7 w-7" />
          </div>
          <h1 className="font-display text-2xl font-bold text-foreground">404 – Page Not Found</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            The page you requested does not exist or may have been moved.
          </p>
          <Button asChild className="mt-6">
            <Link href="/dashboard">Return to Dashboard</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
