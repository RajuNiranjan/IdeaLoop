import type { ReactNode } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";

import { EmptyState } from "@/components/common/empty-state";
import { TableLoadingSkeleton } from "@/components/common/loading-skeleton";
import { PaginationControls } from "@/components/common/pagination-controls";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import type { PaginationMeta } from "@/types/api";

export interface DataColumn<T> {
  key: string;
  header: string;
  sortKey?: string;
  className?: string;
  render: (row: T) => ReactNode;
}

interface DataTableProps<T> {
  columns: DataColumn<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  isLoading?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  emptyAction?: ReactNode;
  meta?: PaginationMeta;
  onPageChange?: (page: number) => void;
  sortBy?: string;
  sortOrder?: "asc" | "desc";
  onSortChange?: (sortKey: string) => void;
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  isLoading = false,
  emptyTitle = "No records found",
  emptyDescription = "Try adjusting your filters or create a new item.",
  emptyAction,
  meta,
  onPageChange,
  sortBy,
  sortOrder,
  onSortChange,
}: DataTableProps<T>) {
  if (isLoading) {
    return <TableLoadingSkeleton />;
  }

  if (rows.length === 0) {
    return (
      <EmptyState
        title={emptyTitle}
        description={emptyDescription}
        action={emptyAction}
      />
    );
  }

  return (
    <div className="surface-glass overflow-hidden rounded-3xl">
      <Table>
        <TableHeader>
          <TableRow className="hover:bg-transparent">
            {columns.map((col) => {
              const isSortable = Boolean(col.sortKey && onSortChange);
              const isActiveSort = Boolean(col.sortKey && sortBy === col.sortKey);

              return (
                <TableHead
                  key={col.key}
                  className={col.className}
                  aria-sort={
                    isActiveSort
                      ? sortOrder === "asc"
                        ? "ascending"
                        : "descending"
                      : isSortable
                        ? "none"
                        : undefined
                  }
                >
                  {isSortable && col.sortKey ? (
                    <button
                      type="button"
                      onClick={() => onSortChange?.(col.sortKey!)}
                      className={cn(
                        "group inline-flex items-center gap-1.5 uppercase tracking-wider transition-colors hover:text-foreground cursor-pointer",
                        isActiveSort && "text-foreground"
                      )}
                    >
                      <span>{col.header}</span>
                      {isActiveSort ? (
                        sortOrder === "asc" ? (
                          <ArrowUp className="h-3.5 w-3.5 text-primary" />
                        ) : (
                          <ArrowDown className="h-3.5 w-3.5 text-primary" />
                        )
                      ) : (
                        <ArrowUpDown className="h-3.5 w-3.5 opacity-45 transition-opacity group-hover:opacity-90" />
                      )}
                    </button>
                  ) : (
                    col.header
                  )}
                </TableHead>
              );
            })}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={rowKey(row)}>
              {columns.map((col) => (
                <TableCell key={col.key} className={col.className}>
                  {col.render(row)}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {meta && onPageChange ? (
        <PaginationControls meta={meta} onPageChange={onPageChange} />
      ) : null}
    </div>
  );
}
