import { Badge } from "@/components/ui/badge";
import {
  IDEA_STATUS_LABELS,
  IDEA_STATUS_VARIANTS,
  MILESTONE_STATUS_LABELS,
  PROJECT_STATUS_LABELS,
} from "@/lib/constants";
import type { Role } from "@/types/auth";
import type { IdeaStatus } from "@/types/idea";
import type { MilestoneStatus, ProjectStatus } from "@/types/implementation";

export function IdeaStatusBadge({ status }: { status: IdeaStatus }) {
  return <Badge variant={IDEA_STATUS_VARIANTS[status]}>{IDEA_STATUS_LABELS[status]}</Badge>;
}

export function ProjectStatusBadge({ status }: { status: ProjectStatus }) {
  const variant =
    status === "COMPLETED"
      ? "success"
      : status === "IN_PROGRESS"
      ? "default"
      : status === "ON_HOLD"
      ? "warning"
      : status === "CANCELLED"
      ? "destructive"
      : "secondary";
  return <Badge variant={variant}>{PROJECT_STATUS_LABELS[status]}</Badge>;
}

export function MilestoneStatusBadge({ status }: { status: MilestoneStatus }) {
  const variant =
    status === "COMPLETED"
      ? "success"
      : status === "IN_PROGRESS"
      ? "info"
      : status === "BLOCKED"
      ? "destructive"
      : "secondary";
  return <Badge variant={variant}>{MILESTONE_STATUS_LABELS[status]}</Badge>;
}

export function RoleBadge({ role }: { role: Role }) {
  const variant =
    role === "SUPERADMIN" ? "destructive" : role === "ADMIN" ? "default" : "secondary";
  return <Badge variant={variant}>{role}</Badge>;
}
