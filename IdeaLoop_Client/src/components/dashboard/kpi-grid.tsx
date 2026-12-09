import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Lightbulb,
  PauseCircle,
  Rocket,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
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
      tone: "text-primary bg-primary/15 border-primary/25",
    },
    {
      label: "Under Review",
      value: overview.under_review_ideas,
      subtext: `${overview.needs_revision_ideas} needing revision · ${overview.parked_ideas} parked`,
      icon: Clock,
      tone: "text-amber-600 dark:text-amber-300 bg-amber-500/10 border-amber-500/20",
    },
    {
      label: "Approved & Active",
      value: overview.approved_ideas + overview.in_implementation_ideas + overview.completed_ideas,
      subtext: `${overview.approval_rate_percentage.toFixed(1)}% approval rate`,
      icon: CheckCircle2,
      tone: "text-emerald-600 dark:text-emerald-300 bg-emerald-500/10 border-emerald-500/20",
    },
    {
      label: "In Implementation",
      value: overview.in_implementation_ideas,
      subtext: `${overview.completed_ideas} completed · ${overview.total_implementation_projects} projects`,
      icon: Rocket,
      tone: "text-sky-600 dark:text-sky-300 bg-sky-500/10 border-sky-500/20",
    },
    {
      label: "Average AI Score",
      value:
        overview.average_evaluation_score !== null
          ? `${overview.average_evaluation_score.toFixed(1)}/100`
          : "—",
      subtext: "Weighted multi-criteria evaluation",
      icon: Sparkles,
      tone: "text-primary bg-primary/10 border-primary/20",
    },
    {
      label: "Planned Impact Metrics",
      value: overview.planned_impact_metrics_count,
      subtext: `${overview.realised_impact_metrics_count} with realised actuals`,
      icon: TrendingUp,
      tone: "text-cyan-600 dark:text-cyan-300 bg-cyan-500/10 border-cyan-500/20",
    },
    {
      label: "Needs Revision",
      value: overview.needs_revision_ideas,
      subtext: "Awaiting author updates",
      icon: AlertCircle,
      tone: "text-orange-600 dark:text-orange-300 bg-orange-500/10 border-orange-500/20",
    },
    {
      label: "Avg Project Progress",
      value: impact ? `${impact.average_progress_percentage.toFixed(0)}%` : "0%",
      subtext: impact ? `${impact.completed_projects} completed projects` : "Milestone tracking",
      icon: PauseCircle,
      tone: "text-muted-foreground bg-secondary border-border",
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
            variant={isHero ? "aura" : "default"}
            className="hover:-translate-y-0.5"
          >
            <CardContent className="flex items-start justify-between p-5">
              <div className="space-y-1.5">
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  {card.label}
                </p>
                <p
                  className={cn(
                    "font-display font-bold tracking-tight text-foreground tabular-nums",
                    isHero ? "text-3xl" : "text-2xl"
                  )}
                >
                  {card.value}
                </p>
                <p className="text-xs text-muted-foreground">{card.subtext}</p>
              </div>
              <div
                className={cn(
                  "flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border",
                  card.tone
                )}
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
