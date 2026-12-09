"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck, Sliders } from "lucide-react";
import { toast } from "sonner";

import { PermissionGuard } from "@/components/auth/guards";
import { DataTable, type DataColumn } from "@/components/common/data-table";
import { ErrorState } from "@/components/common/error-state";
import { PageHeader } from "@/components/common/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import { getErrorMessage } from "@/services/api/error-handler";
import { userService } from "@/services/user.service";
import type { AuditLogEntry } from "@/types/user";

export default function AdminPage() {
  const queryClient = useQueryClient();
  const [auditPage, setAuditPage] = useState(1);
  const [actionFilter, setActionFilter] = useState("");

  const [evalModel, setEvalModel] = useState("gpt-4o-mini");
  const [embeddingModel, setEmbeddingModel] = useState("text-embedding-3-small");
  const [highThreshold, setHighThreshold] = useState("0.82");
  const [mediumThreshold, setMediumThreshold] = useState("0.65");

  const configsQuery = useQuery({
    queryKey: ["admin", "configs"],
    queryFn: () => userService.getConfigs(),
  });

  const auditQuery = useQuery({
    queryKey: ["admin", "audit-logs", auditPage, actionFilter],
    queryFn: () =>
      userService.getAuditLogs({
        page: auditPage,
        page_size: 20,
        action: actionFilter || undefined,
      }),
  });

  const updateAiMutation = useMutation({
    mutationFn: () =>
      userService.updateAIConfig({
        evaluation_model: evalModel.trim(),
        embedding_model: embeddingModel.trim(),
        similarity_high_threshold: Number(highThreshold),
        similarity_medium_threshold: Number(mediumThreshold),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin"] });
      toast.success("AI configuration updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const auditColumns: DataColumn<AuditLogEntry>[] = [
    {
      key: "action",
      header: "Action",
      render: (row) => <Badge variant="outline">{row.action}</Badge>,
    },
    {
      key: "entity",
      header: "Entity",
      render: (row) => (
        <span className="font-mono text-xs text-foreground">
          {row.entity_type} {row.entity_id ? `(${row.entity_id.slice(0, 8)}…)` : ""}
        </span>
      ),
    },
    {
      key: "ip",
      header: "IP / Request",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {row.ip_address ?? "—"}
        </span>
      ),
    },
    {
      key: "created_at",
      header: "Timestamp",
      render: (row) => (
        <span className="text-xs text-muted-foreground">{formatDateTime(row.created_at)}</span>
      ),
    },
  ];

  return (
    <PermissionGuard permission={PERMISSIONS.ADMIN_CONFIGURE} redirectToForbidden>
      <div className="space-y-6">
        <PageHeader
          title="System Administration"
          description="Manage AI engine settings, platform configuration, and immutable audit trails."
          breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Administration" }]}
        />

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sliders className="h-4 w-4 text-primary" />
                AI Engine Configuration
              </CardTitle>
              <CardDescription>
                Configure OpenAI models and semantic similarity thresholds (SUPERADMIN only).
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label htmlFor="ai-eval-model">Evaluation Model</Label>
                  <Input
                    id="ai-eval-model"
                    value={evalModel}
                    onChange={(e) => setEvalModel(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="ai-embed-model">Embedding Model</Label>
                  <Input
                    id="ai-embed-model"
                    value={embeddingModel}
                    onChange={(e) => setEmbeddingModel(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="sim-high">High Similarity Threshold</Label>
                  <Input
                    id="sim-high"
                    type="number"
                    step="0.01"
                    min="0"
                    max="1"
                    value={highThreshold}
                    onChange={(e) => setHighThreshold(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="sim-med">Medium Similarity Threshold</Label>
                  <Input
                    id="sim-med"
                    type="number"
                    step="0.01"
                    min="0"
                    max="1"
                    value={mediumThreshold}
                    onChange={(e) => setMediumThreshold(e.target.value)}
                  />
                </div>
              </div>
              <Button
                size="sm"
                isLoading={updateAiMutation.isPending}
                onClick={() => updateAiMutation.mutate()}
              >
                Save AI Configuration
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-primary" />
                Stored Application Configurations
              </CardTitle>
              <CardDescription>Active configuration entries in PostgreSQL</CardDescription>
            </CardHeader>
            <CardContent>
              {configsQuery.isLoading ? (
                <p className="text-sm text-muted-foreground">Loading configurations...</p>
              ) : (configsQuery.data ?? []).length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  Using environment defaults. Save AI configuration to override.
                </p>
              ) : (
                <div className="space-y-3">
                  {(configsQuery.data ?? []).map((cfg) => (
                    <div
                      key={cfg.id}
                      className="rounded-lg border border-border bg-secondary/30 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between font-semibold">
                        <span>{cfg.key}</span>
                        <span className="text-muted-foreground">
                          {formatDateTime(cfg.updated_at)}
                        </span>
                      </div>
                      <pre className="mt-1.5 overflow-x-auto text-[11px] text-muted-foreground">
                        {JSON.stringify(cfg.value, null, 2)}
                      </pre>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-semibold text-foreground">System Audit Trail</h2>
            <Input
              placeholder="Filter by action (e.g. USER_ROLE_CHANGED)..."
              className="max-w-xs"
              value={actionFilter}
              onChange={(e) => {
                setActionFilter(e.target.value);
                setAuditPage(1);
              }}
            />
          </div>
          {auditQuery.isError ? (
            <ErrorState
              title="Failed to load audit logs"
              error={auditQuery.error}
              onRetry={() => auditQuery.refetch()}
            />
          ) : (
            <DataTable
              columns={auditColumns}
              rows={auditQuery.data?.data ?? []}
              rowKey={(row) => row.id}
              isLoading={auditQuery.isLoading}
              meta={auditQuery.data?.meta}
              onPageChange={setAuditPage}
            />
          )}
        </div>
      </div>
    </PermissionGuard>
  );
}
