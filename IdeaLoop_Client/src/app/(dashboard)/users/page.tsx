"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Search, Shield, UserCheck, UserX } from "lucide-react";
import { toast } from "sonner";

import { PermissionGuard } from "@/components/auth/guards";
import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { DataTable, type DataColumn } from "@/components/common/data-table";
import { ErrorState } from "@/components/common/error-state";
import { PageHeader } from "@/components/common/page-header";
import { RoleBadge } from "@/components/common/status-badge";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useCurrentUser } from "@/hooks/use-current-user";
import { useHasPermission } from "@/hooks/use-permissions";
import { PERMISSIONS } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";
import { getErrorMessage } from "@/services/api/error-handler";
import { userService } from "@/services/user.service";
import type { Role } from "@/types/auth";
import type { UserListFilters, UserProfile } from "@/types/user";

export default function UsersPage() {
  const { user: currentUser } = useCurrentUser();
  const canManageUsers = useHasPermission(PERMISSIONS.USERS_MANAGE);
  const queryClient = useQueryClient();

  const [filters, setFilters] = useState<UserListFilters>({
    page: 1,
    page_size: 15,
    search: "",
    role: "",
    is_active: "",
  });

  const [pendingRoleChange, setPendingRoleChange] = useState<{
    user: UserProfile;
    newRole: Role;
  } | null>(null);

  const [pendingStatusChange, setPendingStatusChange] = useState<{
    user: UserProfile;
    isActive: boolean;
  } | null>(null);

  const usersQuery = useQuery({
    queryKey: ["users", "list", filters],
    queryFn: () => userService.getUsers(filters),
  });

  const roleMutation = useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: Role }) =>
      userService.updateUserRole(userId, { role }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      setPendingRoleChange(null);
      toast.success("User role updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const statusMutation = useMutation({
    mutationFn: ({ userId, is_active }: { userId: string; is_active: boolean }) =>
      userService.updateUserStatus(userId, { is_active }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      setPendingStatusChange(null);
      toast.success("User status updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const columns: DataColumn<UserProfile>[] = [
    {
      key: "user",
      header: "User",
      render: (row) => (
        <div className="flex items-center gap-3">
          <Avatar className="h-8 w-8">
            <AvatarImage src={row.profile_picture ?? undefined} alt={row.full_name} />
            <AvatarFallback>{row.full_name.slice(0, 2).toUpperCase()}</AvatarFallback>
          </Avatar>
          <div>
            <p className="font-medium text-foreground">{row.full_name}</p>
            <p className="text-xs text-muted-foreground">{row.email}</p>
          </div>
        </div>
      ),
    },
    {
      key: "role",
      header: "Role",
      render: (row) => <RoleBadge role={row.role} />,
    },
    {
      key: "status",
      header: "Status",
      render: (row) => (
        <div className="flex items-center gap-1.5">
          <Badge variant={row.is_active ? "success" : "destructive"}>
            {row.is_active ? "Active" : "Inactive"}
          </Badge>
          {row.is_verified ? <Badge variant="outline">Verified</Badge> : null}
        </div>
      ),
    },
    {
      key: "last_login",
      header: "Last Login",
      render: (row) => (
        <span className="text-xs text-muted-foreground">{formatDate(row.last_login_at)}</span>
      ),
    },
    {
      key: "created",
      header: "Joined",
      render: (row) => (
        <span className="text-xs text-muted-foreground">{formatDate(row.created_at)}</span>
      ),
    },
    {
      key: "actions",
      header: "Controls",
      className: "text-right",
      render: (row) => {
        if (!canManageUsers || row.id === currentUser?.id) {
          return (
            <span className="text-xs text-muted-foreground">
              {row.id === currentUser?.id ? "Current user" : "View only"}
            </span>
          );
        }

        return (
          <div className="flex items-center justify-end gap-2">
            <Select
              aria-label={`Change role for ${row.full_name}`}
              className="h-8 w-32 text-xs"
              value={row.role}
              onChange={(e) =>
                setPendingRoleChange({ user: row, newRole: e.target.value as Role })
              }
            >
              <option value="USER">USER</option>
              <option value="ADMIN">ADMIN</option>
              <option value="SUPERADMIN">SUPERADMIN</option>
            </Select>
            <Button
              size="sm"
              variant={row.is_active ? "outline" : "default"}
              onClick={() =>
                setPendingStatusChange({ user: row, isActive: !row.is_active })
              }
            >
              {row.is_active ? (
                <>
                  <UserX className="h-3.5 w-3.5" /> Deactivate
                </>
              ) : (
                <>
                  <UserCheck className="h-3.5 w-3.5" /> Activate
                </>
              )}
            </Button>
          </div>
        );
      },
    },
  ];

  return (
    <PermissionGuard permission={PERMISSIONS.USERS_LIST} redirectToForbidden>
      <div className="space-y-6">
        <PageHeader
          title="User Directory & Access Control"
          description="View platform members. Role assignment and account activation are restricted to SUPERADMIN."
          breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Users" }]}
          actions={
            !canManageUsers ? (
              <Badge variant="outline" className="gap-1">
                <Shield className="h-3.5 w-3.5" /> Read-only (ADMIN)
              </Badge>
            ) : null
          }
        />

        <div className="grid gap-3 rounded-xl border border-border bg-card p-4 sm:grid-cols-3">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search by name or email..."
              value={filters.search ?? ""}
              onChange={(e) =>
                setFilters((prev) => ({ ...prev, page: 1, search: e.target.value }))
              }
              className="pl-9"
            />
          </div>
          <Select
            aria-label="Filter by role"
            value={filters.role ?? ""}
            onChange={(e) =>
              setFilters((prev) => ({ ...prev, page: 1, role: e.target.value as Role | "" }))
            }
          >
            <option value="">All Roles</option>
            <option value="USER">USER</option>
            <option value="ADMIN">ADMIN</option>
            <option value="SUPERADMIN">SUPERADMIN</option>
          </Select>
          <Select
            aria-label="Filter by active status"
            value={filters.is_active === "" ? "" : String(filters.is_active)}
            onChange={(e) =>
              setFilters((prev) => ({
                ...prev,
                page: 1,
                is_active:
                  e.target.value === "" ? "" : e.target.value === "true",
              }))
            }
          >
            <option value="">All Statuses</option>
            <option value="true">Active</option>
            <option value="false">Inactive</option>
          </Select>
        </div>

        {usersQuery.isError ? (
          <ErrorState
            title="Could not load users"
            error={usersQuery.error}
            onRetry={() => usersQuery.refetch()}
          />
        ) : (
          <DataTable
            columns={columns}
            rows={usersQuery.data?.data ?? []}
            rowKey={(row) => row.id}
            isLoading={usersQuery.isLoading}
            meta={usersQuery.data?.meta}
            onPageChange={(page) => setFilters((prev) => ({ ...prev, page }))}
          />
        )}

        <ConfirmDialog
          open={pendingRoleChange !== null}
          onOpenChange={(open) => {
            if (!open) setPendingRoleChange(null);
          }}
          title="Confirm Role Change"
          description={
            pendingRoleChange
              ? `Change ${pendingRoleChange.user.full_name}'s role from ${pendingRoleChange.user.role} to ${pendingRoleChange.newRole}? This action is recorded in the audit log.`
              : ""
          }
          confirmLabel="Update Role"
          isLoading={roleMutation.isPending}
          onConfirm={() => {
            if (pendingRoleChange) {
              roleMutation.mutate({
                userId: pendingRoleChange.user.id,
                role: pendingRoleChange.newRole,
              });
            }
          }}
        />

        <ConfirmDialog
          open={pendingStatusChange !== null}
          onOpenChange={(open) => {
            if (!open) setPendingStatusChange(null);
          }}
          title={
            pendingStatusChange?.isActive ? "Activate User Account" : "Deactivate User Account"
          }
          description={
            pendingStatusChange
              ? `Are you sure you want to ${
                  pendingStatusChange.isActive ? "activate" : "deactivate"
                } ${pendingStatusChange.user.full_name}? Deactivating revokes all active sessions.`
              : ""
          }
          confirmLabel={pendingStatusChange?.isActive ? "Activate" : "Deactivate"}
          variant={pendingStatusChange?.isActive ? "default" : "destructive"}
          isLoading={statusMutation.isPending}
          onConfirm={() => {
            if (pendingStatusChange) {
              statusMutation.mutate({
                userId: pendingStatusChange.user.id,
                is_active: pendingStatusChange.isActive,
              });
            }
          }}
        />
      </div>
    </PermissionGuard>
  );
}
