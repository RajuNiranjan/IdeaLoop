"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { EmptyState } from "@/components/common/empty-state";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { IDEA_STATUS_LABELS } from "@/lib/constants";
import { formatDate } from "@/lib/utils";
import type { DepartmentStat, ImpactDashboard, StatusStat } from "@/types/dashboard";
import type { IdeaEvaluation } from "@/types/evaluation";
import type { IdeaListItem } from "@/types/idea";

const STATUS_COLORS = [
  "var(--chart-1)",
  "var(--chart-3)",
  "var(--chart-4)",
  "var(--chart-5)",
  "var(--chart-2)",
  "#a855f7",
  "#ec4899",
  "#ef4444",
];

const TOOLTIP_STYLE = {
  backgroundColor: "var(--popover)",
  borderColor: "var(--border)",
  borderRadius: "1rem",
  color: "var(--popover-foreground)",
  boxShadow: "0 12px 30px -10px rgba(0,0,0,0.35)",
  fontSize: "12px",
};

interface DashboardChartsProps {
  statusStats: StatusStat[];
  departmentStats: DepartmentStat[];
  impactStats?: ImpactDashboard;
  recentIdeas: IdeaListItem[];
  evaluations: IdeaEvaluation[];
}

export function DashboardCharts({
  statusStats,
  departmentStats,
  impactStats,
  recentIdeas,
  evaluations,
}: DashboardChartsProps) {
  const statusData = statusStats
    .filter((s) => s.count > 0)
    .map((s) => ({
      name: IDEA_STATUS_LABELS[s.status],
      count: s.count,
    }));

  const timelineMap = new Map<string, number>();
  for (const idea of recentIdeas) {
    const day = formatDate(idea.submitted_at, "MMM d");
    timelineMap.set(day, (timelineMap.get(day) ?? 0) + 1);
  }
  const timelineData = Array.from(timelineMap.entries()).map(([date, submissions]) => ({
    date,
    submissions,
  }));

  const scoreBands = [
    { band: "0-49", count: 0 },
    { band: "50-69", count: 0 },
    { band: "70-84", count: 0 },
    { band: "85-100", count: 0 },
  ];
  for (const ev of evaluations) {
    if (ev.overall_score < 50 && scoreBands[0]) scoreBands[0].count += 1;
    else if (ev.overall_score < 70 && scoreBands[1]) scoreBands[1].count += 1;
    else if (ev.overall_score < 85 && scoreBands[2]) scoreBands[2].count += 1;
    else if (scoreBands[3]) scoreBands[3].count += 1;
  }

  const impactData = (impactStats?.by_unit ?? []).map((u) => ({
    unit: u.unit,
    Planned: u.total_planned,
    Realised: u.total_realised,
  }));

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* 1. Ideas by Status */}
      <Card>
        <CardHeader>
          <CardTitle>Ideas by Workflow Status</CardTitle>
          <CardDescription>Distribution across review and delivery stages</CardDescription>
        </CardHeader>
        <CardContent className="h-72">
          {statusData.length === 0 ? (
            <EmptyState title="No status data" description="Submit ideas to view workflow breakdown." />
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={statusData}
                  dataKey="count"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={58}
                  outerRadius={90}
                  paddingAngle={4}
                  stroke="none"
                >
                  {statusData.map((_, idx) => (
                    <Cell key={idx} fill={STATUS_COLORS[idx % STATUS_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </CardContent>
      </Card>

      {/* 2. Department-wise Distribution */}
      <Card>
        <CardHeader>
          <CardTitle>Department Distribution</CardTitle>
          <CardDescription>Total vs approved ideas per department</CardDescription>
        </CardHeader>
        <CardContent className="h-72">
          {departmentStats.length === 0 ? (
            <EmptyState title="No department data" description="No ideas have been submitted yet." />
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={departmentStats}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                <XAxis
                  dataKey="department"
                  tick={{ fontSize: 11, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar
                  dataKey="count"
                  name="Total Ideas"
                  fill="var(--chart-1)"
                  radius={[8, 8, 0, 0]}
                />
                <Bar
                  dataKey="approved_count"
                  name="Approved"
                  fill="var(--chart-3)"
                  radius={[8, 8, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          )}
        </CardContent>
      </Card>

      {/* 3. Ideas Submitted Over Time */}
      <Card>
        <CardHeader>
          <CardTitle>Submission Velocity</CardTitle>
          <CardDescription>Recent ideas submitted over time</CardDescription>
        </CardHeader>
        <CardContent className="h-72">
          {timelineData.length === 0 ? (
            <EmptyState title="No timeline data" description="Submissions will appear here over time." />
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={timelineData}>
                <defs>
                  <linearGradient id="velocityGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="var(--brand-primary)" stopOpacity={0.38} />
                    <stop offset="95%" stopColor="var(--brand-primary)" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                <XAxis
                  dataKey="date"
                  tick={{ fontSize: 11, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Area
                  type="monotone"
                  dataKey="submissions"
                  name="Ideas Submitted"
                  stroke="var(--brand-primary)"
                  strokeWidth={2.5}
                  fill="url(#velocityGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </CardContent>
      </Card>

      {/* 4. Planned vs Realised Business Impact */}
      <Card>
        <CardHeader>
          <CardTitle>Planned vs Realised Business Impact</CardTitle>
          <CardDescription>Aggregated metrics grouped by unit</CardDescription>
        </CardHeader>
        <CardContent className="h-72">
          {impactData.length === 0 ? (
            <EmptyState
              title="No impact metrics yet"
              description="Approved implementation projects can record planned and actual metrics."
            />
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={impactData}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                <XAxis
                  dataKey="unit"
                  tick={{ fontSize: 11, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar dataKey="Planned" fill="var(--chart-2)" radius={[8, 8, 0, 0]} />
                <Bar dataKey="Realised" fill="var(--chart-1)" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </CardContent>
      </Card>

      {/* 5. Evaluation Score Distribution */}
      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>AI Evaluation Score Distribution</CardTitle>
          <CardDescription>Weighted overall scores out of 100 across evaluated ideas</CardDescription>
        </CardHeader>
        <CardContent className="h-64">
          {evaluations.length === 0 ? (
            <EmptyState
              title="No AI evaluations yet"
              description="Trigger an AI evaluation on any submitted idea to view score bands."
            />
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={scoreBands}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                <XAxis
                  dataKey="band"
                  tick={{ fontSize: 12, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 12, fill: "var(--chart-tick)" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar
                  dataKey="count"
                  name="Evaluations"
                  fill="var(--brand-secondary)"
                  radius={[10, 10, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
