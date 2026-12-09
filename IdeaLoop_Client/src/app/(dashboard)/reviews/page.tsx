"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, ClipboardCheck } from "lucide-react";

import { PermissionGuard } from "@/components/auth/guards";
import { DataTable, type DataColumn } from "@/components/common/data-table";
import { ErrorState } from "@/components/common/error-state";
import { PageHeader } from "@/components/common/page-header";
import { IdeaStatusBadge } from "@/components/common/status-badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useIdeas } from "@/hooks/use-ideas";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";
import type { IdeaListItem, IdeaStatus } from "@/types/idea";

type QueueStatusFilter = IdeaStatus | "ALL";

const QUEUE_TABS: Array<{ label: string; status: QueueStatusFilter }> = [
  { label: "All", status: "ALL" },
  { label: "Pending Review", status: "SUBMITTED" },
  { label: "Under Review", status: "UNDER_REVIEW" },
  { label: "Needs Revision", status: "NEEDS_REVISION" },
  { label: "Approved", status: "APPROVED" },
  { label: "Parked", status: "PARKED" },
  { label: "In Implementation", status: "IN_IMPLEMENTATION" },
  { label: "Completed", status: "COMPLETED" },
  { label: "Rejected", status: "REJECTED" },
];

export default function ReviewsQueuePage() {
  const [selectedStatus, setSelectedStatus] = useState<QueueStatusFilter>("ALL");
  const [page, setPage] = useState(1);

  const queueQuery = useIdeas({
    page,
    page_size: 15,
    status: selectedStatus === "ALL" ? "" : selectedStatus,
    sort_by: "created_at",
    sort_order: "desc",
  });

  const columns: DataColumn<IdeaListItem>[] = [
    {
      key: "code",
      header: "Code",
      render: (row) => (
        <span className="font-mono text-xs font-semibold text-primary">{row.idea_code}</span>
      ),
    },
    {
      key: "title",
      header: "Idea",
      render: (row) => (
        <div className="max-w-sm">
          <p className="font-medium text-foreground line-clamp-1">{row.title}</p>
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
      key: "score",
      header: "AI Score",
      render: (row) =>
        row.latest_overall_score !== null ? (
          <span className="font-semibold">{row.latest_overall_score.toFixed(1)}/100</span>
        ) : (
          <span className="text-xs text-muted-foreground">Pending</span>
        ),
    },
    {
      key: "status",
      header: "Status",
      render: (row) => <IdeaStatusBadge status={row.status} />,
    },
    {
      key: "submitted",
      header: "Submitted",
      render: (row) => (
        <span className="text-xs text-muted-foreground">{formatDate(row.submitted_at)}</span>
      ),
    },
    {
      key: "action",
      header: "",
      className: "text-right",
      render: (row) => (
        <Button size="sm" variant="outline" asChild>
          <Link href={`/ideas/${row.id}`}>
            <ClipboardCheck className="h-3.5 w-3.5" />
            Review & Decide
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </Button>
      ),
    },
  ];

  return (
    <PermissionGuard permission={PERMISSIONS.REVIEWS_MANAGE} redirectToForbidden>
      <div className="space-y-6">
        <PageHeader
          title="Review & Approval Queue"
          description="Evaluate submissions, record reviewer feedback, and execute workflow decisions."
          breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Reviews" }]}
        />

        <Tabs
          value={selectedStatus}
          onValueChange={(val) => {
            setSelectedStatus(val as QueueStatusFilter);
            setPage(1);
          }}
        >
          <TabsList className="flex-wrap h-auto">
            {QUEUE_TABS.map((tab) => (
              <TabsTrigger key={tab.status} value={tab.status}>
                {tab.label}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>

        {queueQuery.isError ? (
          <ErrorState
            title="Could not load review queue"
            error={queueQuery.error}
            onRetry={() => queueQuery.refetch()}
          />
        ) : (
          <DataTable
            columns={columns}
            rows={queueQuery.data?.data ?? []}
            rowKey={(row) => row.id}
            isLoading={queueQuery.isLoading}
            meta={queueQuery.data?.meta}
            onPageChange={setPage}
            emptyTitle={
              selectedStatus === "ALL"
                ? "No submitted ideas found"
                : `No ideas in '${selectedStatus}'`
            }
            emptyDescription="Select another queue tab to review other submissions."
          />
        )}
      </div>
    </PermissionGuard>
  );
}
