"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { Link2, LogOut, ShieldCheck } from "lucide-react";
import { toast } from "sonner";

import { PageHeader } from "@/components/common/page-header";
import { RoleBadge } from "@/components/common/status-badge";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/use-auth";
import { formatDateTime } from "@/lib/utils";
import { profileFormSchema, type ProfileFormValues } from "@/lib/validators/profile.schema";
import { getErrorMessage } from "@/services/api/error-handler";
import { authService } from "@/services/auth.service";
import { userService } from "@/services/user.service";
import type { OAuthProvider } from "@/types/auth";

export default function ProfilePage() {
  const { user, refreshCurrentUser, logoutAll } = useAuth();

  const form = useForm<ProfileFormValues>({
    resolver: zodResolver(profileFormSchema),
    values: {
      full_name: user?.full_name ?? "",
      profile_picture: user?.profile_picture ?? "",
    },
  });

  const updateMutation = useMutation({
    mutationFn: (values: ProfileFormValues) =>
      userService.updateMyProfile({
        full_name: values.full_name,
        profile_picture: values.profile_picture ? values.profile_picture : null,
      }),
    onSuccess: async () => {
      await refreshCurrentUser();
      toast.success("Profile updated successfully");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  const linkProviderMutation = useMutation({
    mutationFn: (provider: OAuthProvider) => authService.getOAuthLinkUrl(provider),
    onSuccess: (res) => {
      window.location.href = res.authorization_url;
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  if (!user) return null;

  const linkedProviders = new Set(user.oauth_accounts.map((a) => a.provider));
  const initials = user.full_name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader
        title="My Profile & Security"
        description="Manage your display profile, linked OAuth sign-in providers, and active sessions."
        breadcrumbs={[{ label: "Dashboard", href: "/dashboard" }, { label: "Profile" }]}
      />

      <div className="grid gap-6 md:grid-cols-3">
        <Card variant="aura">
          <CardContent className="flex flex-col items-center p-7 text-center space-y-4">
            <Avatar className="h-24 w-24 border-2 border-white/20 shadow-lg">
              <AvatarImage src={user.profile_picture ?? undefined} alt={user.full_name} />
              <AvatarFallback className="bg-primary/15 text-xl font-bold text-primary">
                {initials}
              </AvatarFallback>
            </Avatar>
            <div className="space-y-1">
              <h2 className="font-display text-xl font-bold tracking-tight text-foreground">
                {user.full_name}
              </h2>
              <p className="text-xs text-muted-foreground">{user.email}</p>
            </div>
            <div className="flex flex-wrap justify-center gap-2">
              <RoleBadge role={user.role} />
              <Badge variant={user.is_active ? "success" : "destructive"}>
                {user.is_active ? "Active" : "Inactive"}
              </Badge>
              {user.is_verified ? <Badge variant="info">Verified</Badge> : null}
            </div>
            <div className="w-full border-t border-border/70 pt-4 text-left text-xs text-muted-foreground space-y-1.5">
              <p>Member since: {formatDateTime(user.created_at)}</p>
              <p>Last login: {formatDateTime(user.last_login_at)}</p>
            </div>
          </CardContent>
        </Card>

        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Profile Details</CardTitle>
            <CardDescription>
              Email identity and role privileges are managed exclusively by enterprise SSO and
              administrators.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={form.handleSubmit((vals) => updateMutation.mutate(vals))}
              className="space-y-4"
            >
              <div className="space-y-1.5">
                <Label htmlFor="full_name">Full Name *</Label>
                <Input id="full_name" {...form.register("full_name")} />
                {form.formState.errors.full_name ? (
                  <p className="text-xs text-destructive">
                    {form.formState.errors.full_name.message}
                  </p>
                ) : null}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="email">Corporate Email (read-only)</Label>
                <Input id="email" value={user.email} disabled />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profile_picture">Avatar URL (optional)</Label>
                <Input
                  id="profile_picture"
                  placeholder="https://..."
                  {...form.register("profile_picture")}
                />
                {form.formState.errors.profile_picture ? (
                  <p className="text-xs text-destructive">
                    {form.formState.errors.profile_picture.message}
                  </p>
                ) : null}
              </div>

              <Button type="submit" isLoading={updateMutation.isPending}>
                Save Profile
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-primary" />
            Linked Identity Providers & Sessions
          </CardTitle>
          <CardDescription>
            Explicitly link your Google and Microsoft accounts after authenticating both.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-4">
            <div>
              <p className="text-sm font-medium">Google Workspace</p>
              <p className="text-xs text-muted-foreground">
                {linkedProviders.has("google")
                  ? `Linked (${user.oauth_accounts.find((a) => a.provider === "google")?.provider_email})`
                  : "Not linked"}
              </p>
            </div>
            {linkedProviders.has("google") ? (
              <Badge variant="success">Connected</Badge>
            ) : (
              <Button
                variant="outline"
                size="sm"
                isLoading={linkProviderMutation.isPending}
                onClick={() => linkProviderMutation.mutate("google")}
              >
                <Link2 className="h-3.5 w-3.5" /> Link Google
              </Button>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-4">
            <div>
              <p className="text-sm font-medium">Microsoft Entra ID</p>
              <p className="text-xs text-muted-foreground">
                {linkedProviders.has("microsoft")
                  ? `Linked (${user.oauth_accounts.find((a) => a.provider === "microsoft")?.provider_email})`
                  : "Not linked"}
              </p>
            </div>
            {linkedProviders.has("microsoft") ? (
              <Badge variant="success">Connected</Badge>
            ) : (
              <Button
                variant="outline"
                size="sm"
                isLoading={linkProviderMutation.isPending}
                onClick={() => linkProviderMutation.mutate("microsoft")}
              >
                <Link2 className="h-3.5 w-3.5" /> Link Microsoft
              </Button>
            )}
          </div>

          <div className="flex items-center justify-between border-t border-border pt-4">
            <div>
              <p className="text-sm font-medium text-foreground">Revoke All Active Sessions</p>
              <p className="text-xs text-muted-foreground">
                Signs you out from all browsers and invalidates all refresh token families.
              </p>
            </div>
            <Button variant="destructive" size="sm" onClick={() => logoutAll()}>
              <LogOut className="h-3.5 w-3.5" />
              Sign out everywhere
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
