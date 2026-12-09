"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, Pencil, PlusCircle, Send, Trash2 } from "lucide-react";

import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { DataTable, type DataColumn } from "@/components/common/data-table";
import { ErrorState } from "@/components/common/error-state";
import { PageHeader } from "@/components/common/page-header";
import { IdeaStatusBadge } from "@/components/common/status-badge";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { useDeleteIdea, useIdeas, useSubmitDraft } from "@/hooks/use-ideas";
import { formatDate } from "@/lib/utils";
import type { IdeaListFilters, IdeaListItem } from "@/types/idea";

export default function DraftsPage() {
  const router = useRouter();
  const [page, setPage] = useState(1);
  const [sortBy, setSortBy] = useState<NonNullable<IdeaListFilters["sort_by"]>>("created_at");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [deleteTarget, setDeleteTarget] = useState<IdeaListItem | null>(null);
  const [submitTarget, setSubmitTarget] = useState<IdeaListItem | null>(null);

  const draftsQuery = useIdeas({
    page,
    page_size: 10,
    drafts_only: true,
    sort_by: sortBy,
    sort_order: sortOrder,
  });

  const deleteIdea = useDeleteIdea();
  const submitDraft = useSubmitDraft();

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    await deleteIdea.mutateAsync(deleteTarget.id);
    setDeleteTarget(null);
  };

  const handleConfirmSubmit = async () => {
    if (!submitTarget) return;
    const submitted = await submitDraft.mutateAsync(submitTarget.id);
    setSubmitTarget(null);
    router.push(`/ideas/${submitted.id}`);
  };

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
      key: "status",
      header: "Status",
      render: (row) => <IdeaStatusBadge status={row.status} />,
    },
    {
      key: "updated",
      header: "Last Updated",
      sortKey: "created_at",
      render: (row) => (
        <span className="text-xs text-muted-foreground">{formatDate(row.updated_at)}</span>
      ),
    },
    {
      key: "actions",
      header: "Actions",
      className: "text-right",
      render: (row) => (
        <div className="flex items-center justify-end gap-1">
          <Button variant="ghost" size="icon" asChild title="Preview draft">
            <Link href={`/ideas/${row.id}`}>
              <Eye className="h-4 w-4" />
            </Link>
          </Button>
          <Button variant="ghost" size="icon" asChild title="Edit draft">
            <Link href={`/ideas/${row.id}/edit`}>
              <Pencil className="h-4 w-4" />
            </Link>
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setSubmitTarget(row)}
            title="Submit idea"
          >
            <Send className="h-3.5 w-3.5 mr-1" />
            Submit
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="text-destructive hover:text-destructive"
            onClick={() => setDeleteTarget(row)}
            title="Delete draft"
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Private Drafts"
        description="Drafts are strictly private to you. Edit, delete, or submit them when ready. Once submitted, ideas become read-only."
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Drafts" },
        ]}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Select
              aria-label="Sort drafts"
              value={`${sortBy}:${sortOrder}`}
              onChange={(e) => {
                const [by, order] = e.target.value.split(":") as [
                  NonNullable<IdeaListFilters["sort_by"]>,
                  "asc" | "desc",
                ];
                setSortBy(by);
                setSortOrder(order);
                setPage(1);
              }}
              className="w-44"
            >
              <option value="created_at:desc">Newest First</option>
              <option value="created_at:asc">Oldest First</option>
              <option value="title:asc">Name (A–Z)</option>
              <option value="title:desc">Name (Z–A)</option>
              <option value="department:asc">Department (A–Z)</option>
              <option value="department:desc">Department (Z–A)</option>
            </Select>
            <Button asChild>
              <Link href="/ideas/new">
                <PlusCircle className="h-4 w-4" />
                New Draft / Idea
              </Link>
            </Button>
          </div>
        }
      />

      {draftsQuery.isError ? (
        <ErrorState
          title="Failed to load drafts"
          error={draftsQuery.error}
          onRetry={() => draftsQuery.refetch()}
        />
      ) : (
        <DataTable<IdeaListItem>
          columns={columns}
          rows={draftsQuery.data?.data ?? []}
          meta={draftsQuery.data?.meta}
          isLoading={draftsQuery.isLoading}
          emptyTitle="No saved drafts"
          emptyDescription="Create a new idea and choose 'Save as Draft' to work on it privately."
          onPageChange={setPage}
          rowKey={(row) => row.id}
          sortBy={sortBy}
          sortOrder={sortOrder}
          onSortChange={(nextKey) => {
            const key = nextKey as NonNullable<IdeaListFilters["sort_by"]>;
            if (sortBy === key) {
              setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
            } else {
              setSortBy(key);
              setSortOrder(key === "created_at" ? "desc" : "asc");
            }
            setPage(1);
          }}
        />
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title={`Delete draft ${deleteTarget?.idea_code ?? ""}?`}
        description="This private draft will be permanently removed."
        confirmLabel="Delete Draft"
        variant="destructive"
        isLoading={deleteIdea.isPending}
        onConfirm={handleConfirmDelete}
      />

      <ConfirmDialog
        open={Boolean(submitTarget)}
        onOpenChange={(open) => !open && setSubmitTarget(null)}
        title={`Submit ${submitTarget?.idea_code ?? ""}?`}
        description="Once submitted, this idea becomes read-only and cannot be edited or deleted. If automatic AI processing is enabled, the AI workflow will start in the background."
        confirmLabel="Submit Idea"
        isLoading={submitDraft.isPending}
        onConfirm={handleConfirmSubmit}
      />
    </div>
  );
}
