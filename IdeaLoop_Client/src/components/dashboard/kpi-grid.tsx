import {
  CheckCircle2,
  Clock,
  Lightbulb,
  PauseCircle,
  Rocket,
  Sparkles,
  TrendingUp,
  AlertCircle,
} from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import type { DashboardOverview, ImpactDashboard } from "@/types/dashboard";

interface KPIGridProps {
  overview: DashboardOverview;
  impact?: ImpactDashboard;
}

export function KPIGrid({ overview, impact }: KPIGridProps) {
  const cards = [
    {
      label: "Total Ideas",
      value: overview.total_ideas,
      subtext: `${overview.submitted_ideas} newly submitted`,
      icon: Lightbulb,
      tone: "text-blue-600 bg-blue-50",
    },
    {
      label: "Under Review",
      value: overview.under_review_ideas,
      subtext: `${overview.needs_revision_ideas} needing revision · ${overview.parked_ideas} parked`,
      icon: Clock,
      tone: "text-amber-600 bg-amber-50",
    },
    {
      label: "Approved & Active",
      value: overview.approved_ideas + overview.in_implementation_ideas + overview.completed_ideas,
      subtext: `${overview.approval_rate_percentage.toFixed(1)}% approval rate`,
      icon: CheckCircle2,
      tone: "text-emerald-600 bg-emerald-50",
    },
    {
      label: "In Implementation",
      value: overview.in_implementation_ideas,
      subtext: `${overview.completed_ideas} completed · ${overview.total_implementation_projects} projects`,
      icon: Rocket,
      tone: "text-indigo-600 bg-indigo-50",
    },
    {
      label: "Average AI Score",
      value:
        overview.average_evaluation_score !== null
          ? `${overview.average_evaluation_score.toFixed(1)}/100`
          : "—",
      subtext: "Weighted multi-criteria evaluation",
      icon: Sparkles,
      tone: "text-violet-600 bg-violet-50",
    },
    {
      label: "Planned Impact Metrics",
      value: overview.planned_impact_metrics_count,
      subtext: `${overview.realised_impact_metrics_count} with realised actuals`,
      icon: TrendingUp,
      tone: "text-cyan-600 bg-cyan-50",
    },
    {
      label: "Needs Revision",
      value: overview.needs_revision_ideas,
      subtext: "Awaiting author updates",
      icon: AlertCircle,
      tone: "text-orange-600 bg-orange-50",
    },
    {
      label: "Avg Project Progress",
      value: impact ? `${impact.average_progress_percentage.toFixed(0)}%` : "0%",
      subtext: impact ? `${impact.completed_projects} completed projects` : "Milestone tracking",
      icon: PauseCircle,
      tone: "text-slate-600 bg-slate-100",
    },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {cards.map((card, index) => {
        const Icon = card.icon;
        const isHero = index === 0;
        return (
          <Card
            key={card.label}
            className={
              isHero
                ? "border-0 bg-gradient-to-br from-[#ff6b3d] to-[#e04414] text-white shadow-[0_8px_24px_rgba(255,90,38,0.28)]"
                : undefined
            }
          >
            <CardContent className="flex items-start justify-between p-5">
              <div className="space-y-1">
                <p
                  className={
                    isHero
                      ? "text-xs font-medium text-white/85"
                      : "text-xs font-medium text-muted-foreground"
                  }
                >
                  {card.label}
                </p>
                <p
                  className={
                    isHero
                      ? "text-3xl font-bold tracking-tight text-white tabular-nums"
                      : "text-2xl font-bold tracking-tight text-foreground tabular-nums"
                  }
                >
                  {card.value}
                </p>
                <p
                  className={
                    isHero ? "text-xs text-white/80" : "text-xs text-muted-foreground"
                  }
                >
                  {card.subtext}
                </p>
              </div>
              <div
                className={
                  isHero
                    ? "flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white/20 text-white"
                    : `flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${card.tone}`
                }
              >
                <Icon className="h-4 w-4" />
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
