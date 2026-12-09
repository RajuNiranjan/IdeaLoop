"use client";

import { useState } from "react";
import Link from "next/link";
import { Bell, Check, CheckCheck } from "lucide-react";

import { EmptyState } from "@/components/common/empty-state";
import { ErrorState } from "@/components/common/error-state";
import { PageLoadingSkeleton } from "@/components/common/loading-skeleton";
import { PageHeader } from "@/components/common/page-header";
import { PaginationControls } from "@/components/common/pagination-controls";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  useMarkAllNotificationsRead,
  useMarkNotificationRead,
  useNotifications,
} from "@/hooks/use-notifications";
import { formatRelativeTime } from "@/lib/utils";

export default function NotificationsPage() {
  const [page, setPage] = useState(1);
  const [unreadOnly, setUnreadOnly] = useState(false);

  const notificationsQuery = useNotifications(page, 20, unreadOnly);
  const markRead = useMarkNotificationRead();
  const markAllRead = useMarkAllNotificationsRead();

  if (notificationsQuery.isLoading) return <PageLoadingSkeleton />;
  if (notificationsQuery.isError) {
    return (
      <ErrorState
        title="Could not load notifications"
        error={notificationsQuery.error}
        onRetry={() => notificationsQuery.refetch()}
      />
    );
  }

  const items = notificationsQuery.data?.data ?? [];
  const meta = notificationsQuery.data?.meta;
  const unreadCount = meta?.unread_count ?? 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications"
        description="Updates on idea evaluations, duplicate detections, comments, and approvals."
        breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Notifications" }]}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant={unreadOnly ? "default" : "outline"}
              size="sm"
              onClick={() => {
                setUnreadOnly((v) => !v);
                setPage(1);
              }}
            >
              Unread Only ({unreadCount})
            </Button>
            {unreadCount > 0 ? (
              <Button
                variant="outline"
                size="sm"
                isLoading={markAllRead.isPending}
                onClick={() => markAllRead.mutate()}
              >
                <CheckCheck className="h-4 w-4" />
                Mark all read
              </Button>
            ) : null}
          </div>
        }
      />

      {items.length === 0 ? (
        <EmptyState
          icon={<Bell className="h-5 w-5" />}
          title="No notifications"
          description={
            unreadOnly
              ? "You have no unread notifications."
              : "Activity updates will appear here as your ideas progress."
          }
        />
      ) : (
        <Card>
          <CardContent className="divide-y divide-border p-0">
            {items.map((item) => {
              const targetHref =
                item.reference_type === "idea" && item.reference_id
                  ? `/ideas/${item.reference_id}`
                  : item.reference_type === "implementation_project" && item.reference_id
                  ? `/implementations/${item.reference_id}`
                  : null;

              return (
                <div
                  key={item.id}
                  className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-foreground">{item.title}</span>
                      {!item.is_read ? <Badge variant="info">Unread</Badge> : null}
                    </div>
                    <p className="text-sm text-muted-foreground">{item.message}</p>
                    <p className="text-xs text-muted-foreground">
                      {formatRelativeTime(item.created_at)}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    {targetHref ? (
                      <Button variant="outline" size="sm" asChild>
                        <Link href={targetHref}>Open</Link>
                      </Button>
                    ) : null}
                    {!item.is_read ? (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => markRead.mutate(item.id)}
                      >
                        <Check className="h-4 w-4" />
                        Mark read
                      </Button>
                    ) : null}
                  </div>
                </div>
              );
            })}
          </CardContent>
          <PaginationControls meta={meta} onPageChange={setPage} />
        </Card>
      )}
    </div>
  );
}
