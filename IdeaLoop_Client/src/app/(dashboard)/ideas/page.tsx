"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Eye, Pencil, PlusCircle, RefreshCw, Search, Trash2 } from "lucide-react";

import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { DataTable, type DataColumn } from "@/components/common/data-table";
import { ErrorState } from "@/components/common/error-state";
import { PageHeader } from "@/components/common/page-header";
import { IdeaStatusBadge } from "@/components/common/status-badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useCurrentUser } from "@/hooks/use-current-user";
import { useDeleteIdea, useIdeas } from "@/hooks/use-ideas";
import { DEPARTMENTS, IDEA_STATUS_LABELS, USER_EDITABLE_STATUSES } from "@/lib/constants";
import { formatDate } from "@/lib/utils";
import type { IdeaListFilters, IdeaListItem, IdeaStatus } from "@/types/idea";

function IdeasPageContent() {
  const searchParams = useSearchParams();
  const { user, role } = useCurrentUser();
  const isSuperAdmin = role === "SUPERADMIN";
  const [deleteTarget, setDeleteTarget] = useState<IdeaListItem | null>(null);
  const deleteIdea = useDeleteIdea();

  const [filters, setFilters] = useState<IdeaListFilters>({
    page: 1,
    page_size: 10,
    search: searchParams.get("search") ?? "",
    status: "",
    department: "",
    sort_by: "created_at",
    sort_order: "desc",
    own_only: false,
  });

  const ideasQuery = useIdeas(filters);

  const columns: DataColumn<IdeaListItem>[] = [
    {
      key: "code",
      header: "Code",
      render: (row) => (
        <Link
          href={`/ideas/${row.id}`}
          className="font-mono text-xs font-semibold text-primary hover:underline"
        >
          {row.idea_code}
        </Link>
      ),
    },
    {
      key: "title",
      header: "Title",
      sortKey: "title",
      render: (row) => (
        <div className="max-w-xs">
          <Link
            href={`/ideas/${row.id}`}
            className="font-medium text-foreground hover:text-primary line-clamp-1"
          >
            {row.title}
          </Link>
          <p className="text-xs text-muted-foreground">{row.department}</p>
        </div>
      ),
    },
    {
      key: "submitter",
      header: "Submitter",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {row.submitter?.full_name ?? "Employee"}
        </span>
      ),
    },
    {
      key: "status",
      header: "Status",
      sortKey: "status",
      render: (row) => <IdeaStatusBadge status={row.status} />,
    },
    {
      key: "ai_status",
      header: "AI Workflow",
      render: (row) =>
        row.ai_processing_status ? (
          <span className="text-xs font-medium text-muted-foreground">
            {row.ai_processing_status}
          </span>
        ) : (
          <span className="text-xs text-muted-foreground">—</span>
        ),
    },
    {
      key: "score",
      header: "AI Score",
      sortKey: "score",
      render: (row) =>
        row.latest_overall_score !== null ? (
          <span className="font-semibold text-foreground">
            {row.latest_overall_score.toFixed(1)}/100
          </span>
        ) : (
          <span className="text-xs text-muted-foreground">Not evaluated</span>
        ),
    },
    {
      key: "submitted",
      header: "Submitted",
      sortKey: "submitted_at",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {row.submitted_at ? formatDate(row.submitted_at) : "Draft"}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Actions",
      className: "text-right",
      render: (row) => {
        const canEdit =
          row.submitted_by === user?.id && USER_EDITABLE_STATUSES.has(row.status);
        const isDeleteLockedByStatus =
          row.status === "IN_IMPLEMENTATION" || row.status === "COMPLETED";
        const showDeleteButton =
          isSuperAdmin ||
          (row.submitted_by === user?.id && USER_EDITABLE_STATUSES.has(row.status));

        return (
          <div className="flex items-center justify-end gap-1">
            <Button variant="ghost" size="icon" asChild title="View details">
              <Link href={`/ideas/${row.id}`}>
                <Eye className="h-4 w-4" />
              </Link>
            </Button>
            {canEdit ? (
              <Button variant="ghost" size="icon" asChild title="Edit idea">
                <Link href={`/ideas/${row.id}/edit`}>
                  <Pencil className="h-4 w-4" />
                </Link>
              </Button>
            ) : null}
            {showDeleteButton ? (
              <Button
                variant="ghost"
                size="icon"
                disabled={isDeleteLockedByStatus}
                className="text-destructive hover:text-destructive disabled:opacity-40"
                title={
                  isDeleteLockedByStatus
                    ? "Ideas in implementation or completed cannot be deleted"
                    : "Delete idea"
                }
                aria-label="Delete idea"
                onClick={() => {
                  if (!isDeleteLockedByStatus) {
                    setDeleteTarget(row);
                  }
                }}
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            ) : null}
          </div>
        );
      },
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Submitted Ideas"
        description="Track your submitted innovation proposals, AI processing status, and review outcomes."
        breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Submitted Ideas" }]}
        actions={
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => ideasQuery.refetch()}
              disabled={ideasQuery.isFetching}
            >
              <RefreshCw
                className={`h-4 w-4 ${ideasQuery.isFetching ? "animate-spin" : ""}`}
              />
              Refresh
            </Button>
            <Button asChild>
              <Link href="/ideas/new">
                <PlusCircle className="h-4 w-4" />
                Submit Idea
              </Link>
            </Button>
          </div>
        }
      />

      {/* Filter Bar */}
      <div className="surface-glass grid gap-3 rounded-3xl p-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search by title, description, or IDEA-001..."
            value={filters.search ?? ""}
            onChange={(e) =>
              setFilters((prev) => ({ ...prev, page: 1, search: e.target.value }))
            }
            className="pl-9"
          />
        </div>

        <Select
          aria-label="Filter by status"
          value={filters.status ?? ""}
          onChange={(e) =>
            setFilters((prev) => ({
              ...prev,
              page: 1,
              status: e.target.value as IdeaStatus | "",
            }))
          }
        >
          <option value="">All Statuses</option>
          {(Object.keys(IDEA_STATUS_LABELS) as IdeaStatus[]).map((statusKey) => (
            <option key={statusKey} value={statusKey}>
              {IDEA_STATUS_LABELS[statusKey]}
            </option>
          ))}
        </Select>

        <Select
          aria-label="Filter by department"
          value={filters.department ?? ""}
          onChange={(e) =>
            setFilters((prev) => ({ ...prev, page: 1, department: e.target.value }))
          }
        >
          <option value="">All Departments</option>
          {DEPARTMENTS.map((dept) => (
            <option key={dept} value={dept}>
              {dept}
            </option>
          ))}
        </Select>

        <div className="flex items-center gap-2">
          <Select
            aria-label="Sort ideas"
            value={`${filters.sort_by}:${filters.sort_order}`}
            onChange={(e) => {
              const [sort_by, sort_order] = e.target.value.split(":") as [
                NonNullable<IdeaListFilters["sort_by"]>,
                "asc" | "desc",
              ];
              setFilters((prev) => ({ ...prev, page: 1, sort_by, sort_order }));
            }}
          >
            <option value="created_at:desc">Newest First</option>
            <option value="created_at:asc">Oldest First</option>
            <option value="submitted_at:desc">Recently Submitted</option>
            <option value="submitted_at:asc">Earliest Submitted</option>
            <option value="title:asc">Name (A–Z)</option>
            <option value="title:desc">Name (Z–A)</option>
            <option value="status:asc">Status (A–Z)</option>
            <option value="status:desc">Status (Z–A)</option>
            <option value="department:asc">Department (A–Z)</option>
            <option value="department:desc">Department (Z–A)</option>
            <option value="score:desc">Highest AI Score</option>
            <option value="score:asc">Lowest AI Score</option>
          </Select>
          <Button
            type="button"
            variant={filters.own_only ? "default" : "outline"}
            size="sm"
            onClick={() =>
              setFilters((prev) => ({ ...prev, page: 1, own_only: !prev.own_only }))
            }
          >
            Mine
          </Button>
        </div>
      </div>

      {ideasQuery.isError ? (
        <ErrorState
          title="Failed to load ideas"
          error={ideasQuery.error}
          onRetry={() => ideasQuery.refetch()}
        />
      ) : (
        <DataTable
          columns={columns}
          rows={ideasQuery.data?.data ?? []}
          rowKey={(row) => row.id}
          isLoading={ideasQuery.isLoading}
          meta={ideasQuery.data?.meta}
          onPageChange={(nextPage) => setFilters((prev) => ({ ...prev, page: nextPage }))}
          sortBy={filters.sort_by}
          sortOrder={filters.sort_order}
          onSortChange={(nextKey) => {
            const sortKey = nextKey as NonNullable<IdeaListFilters["sort_by"]>;
            setFilters((prev) => {
              const isSameColumn = prev.sort_by === sortKey;
              const defaultOrder: "asc" | "desc" =
                sortKey === "score" || sortKey === "submitted_at" || sortKey === "created_at"
                  ? "desc"
                  : "asc";
              return {
                ...prev,
                page: 1,
                sort_by: sortKey,
                sort_order: isSameColumn
                  ? prev.sort_order === "asc"
                    ? "desc"
                    : "asc"
                  : defaultOrder,
              };
            });
          }}
          emptyTitle="No matching ideas"
          emptyDescription="Adjust your search or filters, or submit a new innovation idea."
          emptyAction={
            <Button asChild>
              <Link href="/ideas/new">Submit Idea</Link>
            </Button>
          }
        />
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title={`Delete ${deleteTarget?.idea_code ?? ""}?`}
        description="This action archives the idea and removes it from active listings."
        confirmLabel="Delete Idea"
        variant="destructive"
        isLoading={deleteIdea.isPending}
        onConfirm={async () => {
          if (!deleteTarget) return;
          await deleteIdea.mutateAsync(deleteTarget.id);
          setDeleteTarget(null);
        }}
      />
    </div>
  );
}

export default function IdeasPage() {
  return (
    <Suspense fallback={<div className="p-6 text-sm text-muted-foreground">Loading ideas...</div>}>
      <IdeasPageContent />
    </Suspense>
  );
}
