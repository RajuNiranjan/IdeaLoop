import { PERMISSIONS, type Permission } from "@/lib/permissions";

export interface NavItemConfig {
  label: string;
  href: string;
  iconName:
    | "LayoutDashboard"
    | "Lightbulb"
    | "FileEdit"
    | "PlusCircle"
    | "Sparkles"
    | "ClipboardCheck"
    | "Rocket"
    | "Bell"
    | "Users"
    | "ShieldCheck"
    | "UserCircle";
  requiredPermission?: Permission;
}

export const NAVIGATION_ITEMS: NavItemConfig[] = [
  {
    label: "Dashboard",
    href: "/dashboard",
    iconName: "LayoutDashboard",
    requiredPermission: PERMISSIONS.DASHBOARD_VIEW,
  },
  {
    label: "Drafts",
    href: "/ideas/drafts",
    iconName: "FileEdit",
    requiredPermission: PERMISSIONS.IDEAS_CREATE,
  },
  {
    label: "Submitted Ideas",
    href: "/ideas",
    iconName: "Lightbulb",
    requiredPermission: PERMISSIONS.IDEAS_VIEW,
  },
  {
    label: "Submit Idea",
    href: "/ideas/new",
    iconName: "PlusCircle",
    requiredPermission: PERMISSIONS.IDEAS_CREATE,
  },
  {
    label: "Evaluations",
    href: "/evaluations",
    iconName: "Sparkles",
    requiredPermission: PERMISSIONS.EVALUATIONS_VIEW,
  },
  {
    label: "Reviews",
    href: "/reviews",
    iconName: "ClipboardCheck",
    requiredPermission: PERMISSIONS.REVIEWS_MANAGE,
  },
  {
    label: "Implementations",
    href: "/implementations",
    iconName: "Rocket",
    requiredPermission: PERMISSIONS.IMPLEMENTATIONS_VIEW,
  },
  {
    label: "Notifications",
    href: "/notifications",
    iconName: "Bell",
    requiredPermission: PERMISSIONS.NOTIFICATIONS_VIEW,
  },
  {
    label: "Users",
    href: "/users",
    iconName: "Users",
    requiredPermission: PERMISSIONS.USERS_LIST,
  },
  {
    label: "Super Admin",
    href: "/admin",
    iconName: "ShieldCheck",
    requiredPermission: PERMISSIONS.ADMIN_CONFIGURE,
  },
  {
    label: "Profile",
    href: "/profile",
    iconName: "UserCircle",
    requiredPermission: PERMISSIONS.PROFILE_READ,
  },
];
