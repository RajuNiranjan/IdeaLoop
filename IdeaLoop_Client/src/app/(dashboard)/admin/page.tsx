"use client";

import { useEffect, useState } from "react";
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
import { Select } from "@/components/ui/select";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import { getErrorMessage } from "@/services/api/error-handler";
import { userService } from "@/services/user.service";
import type { AuditLogEntry } from "@/types/user";

const AI_PROVIDER_PRESETS: Record<
  string,
  { label: string; baseUrl: string; evalModel: string; embedModel: string }
> = {
  gemini: {
    label: "Google Gemini (AI Studio)",
    baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai/",
    evalModel: "gemini-3.5-flash-lite",
    embedModel: "gemini-embedding-001",
  },
  openai: {
    label: "OpenAI",
    baseUrl: "https://api.openai.com/v1",
    evalModel: "gpt-4o-mini",
    embedModel: "text-embedding-3-small",
  },
  claude: {
    label: "Anthropic Claude (OpenRouter / Proxy)",
    baseUrl: "https://openrouter.ai/api/v1",
    evalModel: "anthropic/claude-3.5-sonnet",
    embedModel: "openai/text-embedding-3-small",
  },
  groq: {
    label: "Groq",
    baseUrl: "https://api.groq.com/openai/v1",
    evalModel: "llama-3.3-70b-versatile",
    embedModel: "gemini-embedding-001",
  },
  ollama: {
    label: "Ollama (Local)",
    baseUrl: "http://host.docker.internal:11434/v1",
    evalModel: "llama3.1",
    embedModel: "nomic-embed-text",
  },
  custom: {
    label: "Custom OpenAI-Compatible",
    baseUrl: "",
    evalModel: "gemini-3.5-flash-lite",
    embedModel: "gemini-embedding-001",
  },
};

export default function AdminPage() {
  const queryClient = useQueryClient();
  const [auditPage, setAuditPage] = useState(1);
  const [actionFilter, setActionFilter] = useState("");

  const [aiEnabled, setAiEnabled] = useState(true);
  const [activeProvider, setActiveProvider] = useState("gemini");
  const [baseUrl, setBaseUrl] = useState(
    "https://generativelanguage.googleapis.com/v1beta/openai/"
  );
  const [evalModel, setEvalModel] = useState("gemini-3.5-flash-lite");
  const [embeddingModel, setEmbeddingModel] = useState("gemini-embedding-001");
  const [highThreshold, setHighThreshold] = useState("0.82");
  const [mediumThreshold, setMediumThreshold] = useState("0.65");
  const [autoAiOnSubmit, setAutoAiOnSubmit] = useState(false);

  const configsQuery = useQuery({
    queryKey: ["admin", "configs"],
    queryFn: () => userService.getConfigs(),
  });

  useEffect(() => {
    const aiCfg = (configsQuery.data ?? []).find((c) => c.key === "ai_settings")?.value;
    if (!aiCfg) return;
    if (typeof aiCfg.ai_enabled === "boolean") setAiEnabled(aiCfg.ai_enabled);
    if (typeof aiCfg.active_provider === "string") setActiveProvider(aiCfg.active_provider);
    if (typeof aiCfg.base_url === "string") setBaseUrl(aiCfg.base_url);
    if (typeof aiCfg.evaluation_model === "string") setEvalModel(aiCfg.evaluation_model);
    if (typeof aiCfg.embedding_model === "string") setEmbeddingModel(aiCfg.embedding_model);
    if (typeof aiCfg.similarity_high_threshold === "number") {
      setHighThreshold(String(aiCfg.similarity_high_threshold));
    }
    if (typeof aiCfg.similarity_medium_threshold === "number") {
      setMediumThreshold(String(aiCfg.similarity_medium_threshold));
    }
    if (typeof aiCfg.auto_ai_on_submit === "boolean") {
      setAutoAiOnSubmit(aiCfg.auto_ai_on_submit);
    }
  }, [configsQuery.data]);

  const handleProviderChange = (provider: string) => {
    setActiveProvider(provider);
    const preset = AI_PROVIDER_PRESETS[provider];
    if (preset && provider !== "custom") {
      setBaseUrl(preset.baseUrl);
      setEvalModel(preset.evalModel);
      setEmbeddingModel(preset.embedModel);
    }
  };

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
        ai_enabled: aiEnabled,
        active_provider: activeProvider,
        base_url: baseUrl.trim(),
        evaluation_model: evalModel.trim(),
        embedding_model: embeddingModel.trim(),
        similarity_high_threshold: Number(highThreshold),
        similarity_medium_threshold: Number(mediumThreshold),
        auto_ai_on_submit: autoAiOnSubmit,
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
              <label className="flex items-start gap-3 rounded-lg border border-border bg-secondary/30 p-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={aiEnabled}
                  onChange={(e) => setAiEnabled(e.target.checked)}
                  className="mt-1 h-4 w-4 rounded border-border accent-primary"
                />
                <div className="space-y-0.5">
                  <span className="text-sm font-medium text-foreground">
                    Enable AI Features Globally
                  </span>
                  <p className="text-xs text-muted-foreground">
                    Master switch for AI Evaluation, Duplicate Embeddings, and Improvement
                    Suggestions across the platform.
                  </p>
                </div>
              </label>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label htmlFor="ai-provider">Active AI Provider</Label>
                  <Select
                    id="ai-provider"
                    value={activeProvider}
                    onChange={(e) => handleProviderChange(e.target.value)}
                  >
                    {Object.entries(AI_PROVIDER_PRESETS).map(([key, preset]) => (
                      <option key={key} value={key}>
                        {preset.label}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="ai-base-url">Provider Base URL</Label>
                  <Input
                    id="ai-base-url"
                    placeholder="https://api.openai.com/v1"
                    value={baseUrl}
                    onChange={(e) => setBaseUrl(e.target.value)}
                  />
                </div>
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
              <label className="flex items-start gap-3 rounded-lg border border-border bg-secondary/30 p-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoAiOnSubmit}
                  onChange={(e) => setAutoAiOnSubmit(e.target.checked)}
                  className="mt-1 h-4 w-4 rounded border-border accent-primary"
                />
                <div className="space-y-0.5">
                  <span className="text-sm font-medium text-foreground">
                    Auto-run AI Pipeline on Idea Submit
                  </span>
                  <p className="text-xs text-muted-foreground">
                    When enabled, submitting an idea automatically triggers AI Evaluation,
                    Duplicate Detection, and Improvement Suggestions in the background. When
                    disabled, users/admins trigger them manually.
                  </p>
                </div>
              </label>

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
