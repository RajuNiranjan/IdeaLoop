"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { PaginationMeta } from "@/types/api";

interface PaginationControlsProps {
  meta?: PaginationMeta;
  onPageChange: (nextPage: number) => void;
}

export function PaginationControls({ meta, onPageChange }: PaginationControlsProps) {
  if (!meta || meta.total_pages <= 1) return null;

  const pages: number[] = [];
  const start = Math.max(1, meta.page - 2);
  const end = Math.min(meta.total_pages, meta.page + 2);
  for (let p = start; p <= end; p++) {
    pages.push(p);
  }

  return (
    <div className="flex flex-col items-center justify-between gap-3 border-t border-border/70 px-5 py-3.5 sm:flex-row">
      <p className="text-xs text-muted-foreground">
        Page <span className="font-mono font-semibold text-foreground">{meta.page}</span> of{" "}
        <span className="font-mono font-semibold text-foreground">{meta.total_pages}</span> ·{" "}
        <span className="font-mono">{meta.total}</span> items
      </p>
      <div className="flex items-center gap-1.5 rounded-full border border-border bg-secondary/50 p-1">
        <Button
          variant="ghost"
          size="sm"
          className="h-7 rounded-full px-2.5 text-xs"
          disabled={!meta.has_prev}
          onClick={() => onPageChange(meta.page - 1)}
          aria-label="Previous"
        >
          <ChevronLeft className="h-3.5 w-3.5" />
          Previous
        </Button>

        <div className="hidden items-center gap-1 sm:flex">
          {pages.map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => onPageChange(p)}
              className={cn(
                "flex h-7 min-w-[1.75rem] items-center justify-center rounded-full px-2 font-mono text-xs font-medium transition-all cursor-pointer",
                p === meta.page
                  ? "bg-primary text-primary-foreground shadow-xs"
                  : "text-muted-foreground hover:bg-card hover:text-foreground"
              )}
            >
              {p}
            </button>
          ))}
        </div>

        <Button
          variant="ghost"
          size="sm"
          className="h-7 rounded-full px-2.5 text-xs"
          disabled={!meta.has_next}
          onClick={() => onPageChange(meta.page + 1)}
          aria-label="Next"
        >
          Next
          <ChevronRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}
