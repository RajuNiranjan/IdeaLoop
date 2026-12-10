"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Bot,
  CheckCircle2,
  KeyRound,
  Lock,
  RefreshCw,
  ShieldCheck,
  Sliders,
  XCircle,
} from "lucide-react";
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import { httpClient } from "@/services/api/client";
import { getErrorMessage } from "@/services/api/error-handler";
import { userService } from "@/services/user.service";
import type {
  AIExecutionLogItem,
  AIProviderItem,
  AIWorkflowRunItem,
  AuditLogEntry,
} from "@/types/user";

interface EditableProviderState {
  enabled: boolean;
  priority: number;
  model: string;
  embedding_model: string;
}

export default function SuperAdminPage() {
  const queryClient = useQueryClient();
  const [auditPage, setAuditPage] = useState(1);
  const [actionFilter, setActionFilter] = useState("");
  const [workflowPage, setWorkflowPage] = useState(1);
  const [logPage, setLogPage] = useState(1);
  const [logProviderFilter, setLogProviderFilter] = useState("");

  // AI Orchestration & Provider State
  const [aiEnabled, setAiEnabled] = useState(true);
  const [autoAiOnSubmit, setAutoAiOnSubmit] = useState(false);
  const [painAreaEnabled, setPainAreaEnabled] = useState(false);
  const [evalWeights, setEvalWeights] = useState({
    feasibility: 0.25,
    business_impact: 0.35,
    cost_effort: 0.20,
    strategic_alignment: 0.20,
    innovation: 0.0,
  });
  const [orchestrationStrategy, setOrchestrationStrategy] = useState<
    "fallback" | "multi_provider" | "primary_only"
  >("fallback");
  const [providerEdits, setProviderEdits] = useState<Record<string, EditableProviderState>>({});

  // SSO Configuration State
  const [googleSsoEnabled, setGoogleSsoEnabled] = useState(true);
  const [microsoftSsoEnabled, setMicrosoftSsoEnabled] = useState(true);

  const aiProvidersQuery = useQuery({
    queryKey: ["admin", "ai-providers"],
    queryFn: () => userService.getAIProviders(),
  });

  const ssoConfigQuery = useQuery({
    queryKey: ["admin", "sso-config"],
    queryFn: () => userService.getSSOConfig(),
  });

  const workflowsQuery = useQuery({
    queryKey: ["admin", "ai-workflows", workflowPage],
    queryFn: () => userService.getAIWorkflows({ page: workflowPage, page_size: 15 }),
  });

  const aiLogsQuery = useQuery({
    queryKey: ["admin", "ai-logs", logPage, logProviderFilter],
    queryFn: () =>
      userService.getAILogs({
        page: logPage,
        page_size: 15,
        provider: logProviderFilter || undefined,
      }),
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

  useEffect(() => {
    const data = aiProvidersQuery.data;
    if (!data) return;
    setAiEnabled(data.ai_enabled);
    setAutoAiOnSubmit(data.auto_ai_on_submit);
    setOrchestrationStrategy(data.orchestration_strategy);
    const nextEdits: Record<string, EditableProviderState> = {};
    for (const p of data.providers) {
      nextEdits[p.id] = {
        enabled: p.enabled,
        priority: p.priority,
        model: p.model,
        embedding_model: p.embedding_model ?? "",
      };
    }
    setProviderEdits(nextEdits);
  }, [aiProvidersQuery.data]);

  useEffect(() => {
    const sso = ssoConfigQuery.data;
    if (!sso) return;
    setGoogleSsoEnabled(sso.google_enabled);
    setMicrosoftSsoEnabled(sso.microsoft_enabled);
  }, [ssoConfigQuery.data]);

  useEffect(() => {
    httpClient
      .get<{ data: { pain_area_enabled: boolean } }>("/ideas/form-config")
      .then((res) => setPainAreaEnabled(Boolean(res.data?.data?.pain_area_enabled)))
      .catch(() => {});

    httpClient
      .get<{ data: Array<{ key: string; value: Record<string, number> }> }>("/admin/configs")
      .then((res) => {
        const cfg = res.data?.data?.find((c) => c.key === "evaluation_weights");
        if (cfg?.value) {
          setEvalWeights((prev) => ({
            feasibility: cfg.value.feasibility ?? prev.feasibility,
            business_impact: cfg.value.business_impact ?? prev.business_impact,
            cost_effort: cfg.value.cost_effort ?? prev.cost_effort,
            strategic_alignment: cfg.value.strategic_alignment ?? prev.strategic_alignment,
            innovation: cfg.value.innovation ?? prev.innovation,
          }));
        }
      })
      .catch(() => {});
  }, []);

  const togglePainAreaMutation = useMutation({
    mutationFn: (next: boolean) =>
      httpClient.put("/admin/configs/pain_area_enabled", {
        value: { enabled: next },
        description: "Show Pain Area field on idea submission form",
      }),
    onSuccess: (_res, next) => {
      setPainAreaEnabled(next);
      toast.success(`Pain Area field ${next ? "enabled" : "disabled"} on idea submission`);
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const saveWeightsMutation = useMutation({
    mutationFn: () =>
      httpClient.put("/admin/configs/evaluation_weights", {
        value: evalWeights,
        description: "AI evaluation scoring weights (must sum to 1.0)",
      }),
    onSuccess: () => toast.success("AI evaluation weights updated"),
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const updateAiMutation = useMutation({
    mutationFn: () => {
      const providersPayload: Record<
        string,
        { enabled: boolean; priority: number; model: string; embedding_model?: string | null }
      > = {};
      for (const [id, st] of Object.entries(providerEdits)) {
        providersPayload[id] = {
          enabled: st.enabled,
          priority: Number(st.priority) || 1,
          model: st.model.trim(),
          embedding_model: st.embedding_model.trim() || null,
        };
      }
      return userService.updateAIProviders({
        ai_enabled: aiEnabled,
        auto_ai_on_submit: autoAiOnSubmit,
        orchestration_strategy: orchestrationStrategy,
        providers: providersPayload,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin"] });
      toast.success("AI automation and provider settings updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const updateSsoMutation = useMutation({
    mutationFn: () =>
      userService.updateSSOConfig({
        google_enabled: googleSsoEnabled,
        microsoft_enabled: microsoftSsoEnabled,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "sso-config"] });
      queryClient.invalidateQueries({ queryKey: ["auth", "sso-providers"] });
      toast.success("SSO provider configuration updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const updateProviderField = (
    providerId: string,
    patch: Partial<EditableProviderState>
  ) => {
    setProviderEdits((prev) => ({
      ...prev,
      [providerId]: {
        ...(prev[providerId] ?? { enabled: true, priority: 1, model: "", embedding_model: "" }),
        ...patch,
      },
    }));
  };

  const workflowColumns: DataColumn<AIWorkflowRunItem>[] = [
    {
      key: "idea",
      header: "Idea ID",
      render: (row) => (
        <span className="font-mono text-xs text-muted-foreground">{row.idea_id.slice(0, 8)}...</span>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (row) => (
        <Badge
          variant={
            row.status === "COMPLETED"
              ? "success"
              : row.status === "FAILED"
                ? "destructive"
                : row.status === "PARTIAL"
                  ? "warning"
                  : "info"
          }
        >
          {row.status}
        </Badge>
      ),
    },
    {
      key: "strategy",
      header: "Strategy",
      render: (row) => <Badge variant="secondary">{row.orchestration_strategy}</Badge>,
    },
    {
      key: "steps",
      header: "Steps Completed",
      render: (row) => (
        <span className="text-xs text-foreground">
          {row.steps_completed.length > 0 ? row.steps_completed.join(", ") : "—"}
        </span>
      ),
    },
    {
      key: "providers",
      header: "Providers Used",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {row.providers_used.length > 0 ? row.providers_used.join(", ") : "—"}
        </span>
      ),
    },
    {
      key: "error",
      header: "Errors",
      render: (row) => (
        <span className="max-w-xs truncate block text-xs text-destructive" title={row.error_message ?? ""}>
          {row.error_message || "None"}
        </span>
      ),
    },
    {
      key: "created_at",
      header: "Triggered At",
      render: (row) => (
        <span className="text-xs text-muted-foreground">{formatDateTime(row.created_at)}</span>
      ),
    },
  ];

  const aiLogColumns: DataColumn<AIExecutionLogItem>[] = [
    {
      key: "provider",
      header: "Provider",
      render: (row) => <Badge variant="outline">{row.provider}</Badge>,
    },
    {
      key: "model",
      header: "Model",
      render: (row) => <span className="font-mono text-xs">{row.model}</span>,
    },
    {
      key: "operation",
      header: "Operation",
      render: (row) => <span className="text-xs">{row.operation}</span>,
    },
    {
      key: "status",
      header: "Status",
      render: (row) => (
        <Badge
          variant={
            row.status === "SUCCESS" || row.status === "FALLBACK_SUCCESS"
              ? "success"
              : "destructive"
          }
        >
          {row.status}
        </Badge>
      ),
    },
    {
      key: "latency",
      header: "Latency",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {row.latency_ms !== null ? `${row.latency_ms} ms` : "—"}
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

  const auditColumns: DataColumn<AuditLogEntry>[] = [
    {
      key: "action",
      header: "Action",
      render: (row) => <Badge variant="info">{row.action}</Badge>,
    },
    {
      key: "entity",
      header: "Entity",
      render: (row) => (
        <div className="text-xs">
          <p className="font-medium text-foreground">{row.entity_type}</p>
          <p className="font-mono text-muted-foreground">{row.entity_id ?? "—"}</p>
        </div>
      ),
    },
    {
      key: "actor",
      header: "Actor ID",
      render: (row) => (
        <span className="font-mono text-xs text-muted-foreground">
          {row.actor_id ? `${row.actor_id.slice(0, 8)}...` : "System"}
        </span>
      ),
    },
    {
      key: "ip",
      header: "IP Address",
      render: (row) => <span className="text-xs text-muted-foreground">{row.ip_address ?? "—"}</span>,
    },
    {
      key: "timestamp",
      header: "Timestamp",
      render: (row) => (
        <span className="text-xs text-muted-foreground">{formatDateTime(row.created_at)}</span>
      ),
    },
  ];

  const providersList: AIProviderItem[] = aiProvidersQuery.data?.providers ?? [];
  const ssoProviders = ssoConfigQuery.data?.providers;

  return (
    <PermissionGuard
      permission={PERMISSIONS.ADMIN_CONFIGURE}
      fallback={
        <ErrorState
          title="Super Admin access required"
          message="This control panel is restricted exclusively to users with the SUPERADMIN role."
        />
      }
    >
      <div className="space-y-6">
        <PageHeader
          title="Super Admin Control Panel"
          description="Centralized management for AI automation, multi-provider orchestration, SSO providers, and system audit trails."
          breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Super Admin" }]}
        />

        <Tabs defaultValue="ai" className="space-y-6">
          <TabsList className="grid w-full grid-cols-2 lg:w-auto lg:inline-grid lg:grid-cols-4">
            <TabsTrigger value="ai" className="gap-2">
              <Bot className="h-4 w-4" />
              AI & Providers
            </TabsTrigger>
            <TabsTrigger value="sso" className="gap-2">
              <KeyRound className="h-4 w-4" />
              SSO Configuration
            </TabsTrigger>
            <TabsTrigger value="workflows" className="gap-2">
              <Activity className="h-4 w-4" />
              Workflows & Usage
            </TabsTrigger>
            <TabsTrigger value="audit" className="gap-2">
              <ShieldCheck className="h-4 w-4" />
              Audit Logs
            </TabsTrigger>
          </TabsList>

          {/* TAB 1: AI AUTOMATION & MULTI-PROVIDER MANAGEMENT */}
          <TabsContent value="ai" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Sliders className="h-4 w-4 text-primary" />
                  Automatic Idea Processing & Orchestration Strategy
                </CardTitle>
                <CardDescription>
                  Control whether newly submitted ideas automatically trigger background AI evaluation,
                  duplicate detection, and improvement suggestions, and how multiple providers collaborate.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <label className="flex items-start gap-3 rounded-lg border border-border p-4 cursor-pointer hover:bg-secondary/30">
                    <input
                      type="checkbox"
                      checked={aiEnabled}
                      onChange={(e) => setAiEnabled(e.target.checked)}
                      className="mt-1 h-4 w-4 rounded border-border"
                    />
                    <div>
                      <p className="text-sm font-medium">Enable AI Engine Globally</p>
                      <p className="text-xs text-muted-foreground">
                        Master switch for all AI evaluation, duplicate detection, and suggestion features.
                      </p>
                    </div>
                  </label>

                  <label className="flex items-start gap-3 rounded-lg border border-border p-4 cursor-pointer hover:bg-secondary/30">
                    <input
                      type="checkbox"
                      checked={autoAiOnSubmit}
                      onChange={(e) => setAutoAiOnSubmit(e.target.checked)}
                      className="mt-1 h-4 w-4 rounded border-border"
                    />
                    <div>
                      <p className="text-sm font-medium">Auto-Process Submitted Ideas</p>
                      <p className="text-xs text-muted-foreground">
                        Automatically run the full AI workflow in the background when a user submits an idea.
                      </p>
                    </div>
                  </label>

                  <label className="flex items-start gap-3 rounded-lg border border-border p-4 cursor-pointer hover:bg-secondary/30">
                    <input
                      type="checkbox"
                      checked={painAreaEnabled}
                      disabled={togglePainAreaMutation.isPending}
                      onChange={(e) => togglePainAreaMutation.mutate(e.target.checked)}
                      className="mt-1 h-4 w-4 rounded border-border"
                    />
                    <div>
                      <p className="text-sm font-medium">Show Pain Area Field on Submission</p>
                      <p className="text-xs text-muted-foreground">
                        Ask users why they got this idea (the pain point) before submitting.
                      </p>
                    </div>
                  </label>
                </div>

                <div className="rounded-lg border border-border p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium">AI Evaluation Scoring Weights</p>
                      <p className="text-xs text-muted-foreground">
                        Default weights for overall score calculation (sum:{" "}
                        {(
                          evalWeights.feasibility +
                          evalWeights.business_impact +
                          evalWeights.cost_effort +
                          evalWeights.strategic_alignment +
                          evalWeights.innovation
                        ).toFixed(2)}
                        )
                      </p>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      disabled={
                        saveWeightsMutation.isPending ||
                        Math.abs(
                          evalWeights.feasibility +
                            evalWeights.business_impact +
                            evalWeights.cost_effort +
                            evalWeights.strategic_alignment +
                            evalWeights.innovation -
                            1
                        ) > 0.01
                      }
                      onClick={() => saveWeightsMutation.mutate()}
                    >
                      {saveWeightsMutation.isPending ? "Saving..." : "Save Weights"}
                    </Button>
                  </div>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                    {(
                      [
                        ["feasibility", "Feasibility"],
                        ["business_impact", "Business Impact"],
                        ["cost_effort", "Cost & Effort"],
                        ["strategic_alignment", "Strategic Alignment"],
                        ["innovation", "Innovation"],
                      ] as const
                    ).map(([key, label]) => (
                      <div key={key} className="space-y-1">
                        <Label htmlFor={`weight-${key}`} className="text-xs">
                          {label}
                        </Label>
                        <Input
                          id={`weight-${key}`}
                          type="number"
                          step="0.05"
                          min="0"
                          max="1"
                          value={evalWeights[key]}
                          onChange={(e) =>
                            setEvalWeights((prev) => ({
                              ...prev,
                              [key]: parseFloat(e.target.value) || 0,
                            }))
                          }
                        />
                      </div>
                    ))}
                  </div>
                </div>

                <div className="max-w-md space-y-1.5">
                  <Label htmlFor="orchestration-strategy">AI Orchestration Strategy</Label>
                  <Select
                    id="orchestration-strategy"
                    value={orchestrationStrategy}
                    onChange={(e) =>
                      setOrchestrationStrategy(
                        e.target.value as "fallback" | "multi_provider" | "primary_only"
                      )
                    }
                  >
                    <option value="fallback">Automatic Failover (Priority Order + Fallback)</option>
                    <option value="multi_provider">
                      Multi-Provider Consensus (Combine Top Enabled Providers)
                    </option>
                    <option value="primary_only">Primary Provider Only (No Fallback)</option>
                  </Select>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Lock className="h-4 w-4 text-primary" />
                  Multi-AI Provider Management
                </CardTitle>
                <CardDescription>
                  Enable or disable AI providers and configure priority and models. API keys and secrets
                  are securely managed exclusively via backend environment variables.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  {providersList.map((provider) => {
                    const edit = providerEdits[provider.id] ?? {
                      enabled: provider.enabled,
                      priority: provider.priority,
                      model: provider.model,
                      embedding_model: provider.embedding_model ?? "",
                    };

                    return (
                      <div
                        key={provider.id}
                        className="rounded-xl border border-border p-4 space-y-3 bg-card"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="text-sm font-semibold">{provider.label}</h3>
                              {provider.has_api_key ? (
                                <Badge variant="success" className="gap-1">
                                  <CheckCircle2 className="h-3 w-3" />
                                  API Key Configured
                                </Badge>
                              ) : (
                                <Badge variant="secondary" className="gap-1">
                                  <XCircle className="h-3 w-3" />
                                  Missing Backend Key
                                </Badge>
                              )}
                            </div>
                            <p className="mt-0.5 text-xs text-muted-foreground">
                              {provider.description}
                            </p>
                          </div>
                          <label className="flex items-center gap-2 text-xs font-medium cursor-pointer">
                            <input
                              type="checkbox"
                              checked={edit.enabled}
                              onChange={(e) =>
                                updateProviderField(provider.id, { enabled: e.target.checked })
                              }
                              className="h-4 w-4 rounded border-border"
                            />
                            Enabled
                          </label>
                        </div>

                        <div className="grid gap-3 sm:grid-cols-3">
                          <div className="space-y-1">
                            <Label className="text-xs">Priority</Label>
                            <Input
                              type="number"
                              min={1}
                              max={100}
                              value={edit.priority}
                              onChange={(e) =>
                                updateProviderField(provider.id, {
                                  priority: Number(e.target.value) || 1,
                                })
                              }
                            />
                          </div>
                          <div className="space-y-1 sm:col-span-2">
                            <Label className="text-xs">Model</Label>
                            <Input
                              value={edit.model}
                              onChange={(e) =>
                                updateProviderField(provider.id, { model: e.target.value })
                              }
                            />
                          </div>
                        </div>

                        {provider.supports_embeddings ? (
                          <div className="space-y-1">
                            <Label className="text-xs">Embedding Model</Label>
                            <Input
                              value={edit.embedding_model}
                              onChange={(e) =>
                                updateProviderField(provider.id, {
                                  embedding_model: e.target.value,
                                })
                              }
                            />
                          </div>
                        ) : null}
                      </div>
                    );
                  })}
                </div>

                <div className="flex justify-end pt-2">
                  <Button
                    onClick={() => updateAiMutation.mutate()}
                    isLoading={updateAiMutation.isPending}
                  >
                    Save AI Configuration
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* TAB 2: SSO CONFIGURATION */}
          <TabsContent value="sso" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <KeyRound className="h-4 w-4 text-primary" />
                  Enterprise SSO Provider Management
                </CardTitle>
                <CardDescription>
                  Control which Single Sign-On providers are available on the login screen and accepted
                  by the authentication server. OAuth client secrets remain stored securely on the backend.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-xl border border-border p-4 flex items-start justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <h3 className="text-sm font-semibold">Google SSO</h3>
                        <Badge variant={ssoProviders?.google?.configured ? "success" : "secondary"}>
                          {ssoProviders?.google?.configured ? "Configured" : "Not Configured"}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Allow users to authenticate with their Google Workspace / OIDC identity.
                      </p>
                    </div>
                    <label className="flex items-center gap-2 text-sm font-medium cursor-pointer">
                      <input
                        type="checkbox"
                        checked={googleSsoEnabled}
                        onChange={(e) => setGoogleSsoEnabled(e.target.checked)}
                        className="h-4 w-4 rounded border-border"
                      />
                      Enabled
                    </label>
                  </div>

                  <div className="rounded-xl border border-border p-4 flex items-start justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <h3 className="text-sm font-semibold">Microsoft SSO</h3>
                        <Badge
                          variant={ssoProviders?.microsoft?.configured ? "success" : "secondary"}
                        >
                          {ssoProviders?.microsoft?.configured ? "Configured" : "Not Configured"}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Allow users to authenticate with Microsoft Entra ID / Azure AD.
                      </p>
                    </div>
                    <label className="flex items-center gap-2 text-sm font-medium cursor-pointer">
                      <input
                        type="checkbox"
                        checked={microsoftSsoEnabled}
                        onChange={(e) => setMicrosoftSsoEnabled(e.target.checked)}
                        className="h-4 w-4 rounded border-border"
                      />
                      Enabled
                    </label>
                  </div>
                </div>

                <div className="flex justify-end">
                  <Button
                    onClick={() => updateSsoMutation.mutate()}
                    isLoading={updateSsoMutation.isPending}
                  >
                    Save SSO Configuration
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* TAB 3: AI WORKFLOWS & PROVIDER USAGE LOGS */}
          <TabsContent value="workflows" className="space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Provider-Wise Usage Summary</h2>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  workflowsQuery.refetch();
                  aiLogsQuery.refetch();
                }}
              >
                <RefreshCw className="h-3.5 w-3.5 mr-1.5" />
                Refresh
              </Button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {(aiLogsQuery.data?.data?.provider_usage ?? []).map((stat) => (
                <Card key={stat.provider}>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm font-medium uppercase">{stat.provider}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-1 text-xs">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Total Calls:</span>
                      <span className="font-semibold">{stat.total_calls}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Success / Failed:</span>
                      <span>
                        <span className="text-emerald-600 font-medium">{stat.success_calls}</span>
                        {" / "}
                        <span className="text-destructive font-medium">{stat.failed_calls}</span>
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Avg Latency:</span>
                      <span>{stat.avg_latency_ms !== null ? `${stat.avg_latency_ms} ms` : "—"}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Tokens:</span>
                      <span>{stat.total_tokens.toLocaleString()}</span>
                    </div>
                  </CardContent>
                </Card>
              ))}
              {(aiLogsQuery.data?.data?.provider_usage ?? []).length === 0 && !aiLogsQuery.isLoading ? (
                <Card className="sm:col-span-2 lg:col-span-4">
                  <CardContent className="py-6 text-center text-sm text-muted-foreground">
                    No AI provider calls have been recorded yet.
                  </CardContent>
                </Card>
              ) : null}
            </div>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Background AI Workflow Runs</CardTitle>
                <CardDescription>
                  Execution history, status, and errors for automatic and manual AI idea workflows.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <DataTable<AIWorkflowRunItem>
                  columns={workflowColumns}
                  rows={workflowsQuery.data?.data ?? []}
                  meta={workflowsQuery.data?.meta}
                  isLoading={workflowsQuery.isLoading}
                  emptyTitle="No AI workflow runs yet"
                  emptyDescription="Background workflow runs appear here when ideas are processed."
                  onPageChange={setWorkflowPage}
                  rowKey={(row) => row.id}
                />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <CardTitle className="text-base">Provider Execution Logs</CardTitle>
                  <CardDescription>
                    Detailed per-provider API calls, fallbacks, timeouts, and latencies.
                  </CardDescription>
                </div>
                <Select
                  value={logProviderFilter}
                  onChange={(e) => {
                    setLogProviderFilter(e.target.value);
                    setLogPage(1);
                  }}
                  className="sm:w-48"
                >
                  <option value="">All providers</option>
                  <option value="openai">OpenAI</option>
                  <option value="anthropic">Anthropic Claude</option>
                  <option value="gemini">Google Gemini</option>
                  <option value="grok">xAI Grok</option>
                </Select>
              </CardHeader>
              <CardContent>
                <DataTable<AIExecutionLogItem>
                  columns={aiLogColumns}
                  rows={aiLogsQuery.data?.data?.logs ?? []}
                  meta={aiLogsQuery.data?.meta}
                  isLoading={aiLogsQuery.isLoading}
                  emptyTitle="No execution logs"
                  emptyDescription="Provider execution logs appear here after AI calls run."
                  onPageChange={setLogPage}
                  rowKey={(row) => row.id}
                />
              </CardContent>
            </Card>
          </TabsContent>

          {/* TAB 4: AUDIT LOGS */}
          <TabsContent value="audit">
            <Card>
              <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <ShieldCheck className="h-4 w-4 text-primary" />
                    Immutable Audit Logs
                  </CardTitle>
                  <CardDescription>
                    Trace configuration changes, role updates, and workflow decisions.
                  </CardDescription>
                </div>
                <Select
                  value={actionFilter}
                  onChange={(e) => {
                    setActionFilter(e.target.value);
                    setAuditPage(1);
                  }}
                  className="sm:w-56"
                >
                  <option value="">All actions</option>
                  <option value="CONFIG_UPDATED">CONFIG_UPDATED</option>
                  <option value="USER_LOGIN">USER_LOGIN</option>
                  <option value="USER_ROLE_CHANGED">USER_ROLE_CHANGED</option>
                  <option value="IDEA_SUBMITTED">IDEA_SUBMITTED</option>
                  <option value="IDEA_EVALUATED">IDEA_EVALUATED</option>
                  <option value="IDEA_STATUS_CHANGED">IDEA_STATUS_CHANGED</option>
                </Select>
              </CardHeader>
              <CardContent>
                <DataTable<AuditLogEntry>
                  columns={auditColumns}
                  rows={auditQuery.data?.data ?? []}
                  meta={auditQuery.data?.meta}
                  isLoading={auditQuery.isLoading}
                  emptyTitle="No audit entries found"
                  emptyDescription="No audit logs match the selected action filter."
                  onPageChange={setAuditPage}
                  rowKey={(row) => row.id}
                />
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </PermissionGuard>
  );
}
