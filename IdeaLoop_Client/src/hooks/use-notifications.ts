"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { useAuth } from "@/hooks/use-auth";
import { getErrorMessage } from "@/services/api/error-handler";
import { notificationService } from "@/services/notification.service";

export const NOTIFICATION_KEYS = {
  all: ["notifications"] as const,
  list: (page: number, unreadOnly: boolean) =>
    ["notifications", "list", page, unreadOnly] as const,
};

export function useNotifications(page = 1, pageSize = 20, unreadOnly = false) {
  const { isAuthenticated } = useAuth();
  return useQuery({
    queryKey: NOTIFICATION_KEYS.list(page, unreadOnly),
    queryFn: () =>
      notificationService.getNotifications({
        page,
        page_size: pageSize,
        unread_only: unreadOnly,
      }),
    enabled: isAuthenticated,
    refetchInterval: 60_000,
  });
}

export function useMarkNotificationRead() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => notificationService.markAsRead(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: NOTIFICATION_KEYS.all });
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });
}

export function useMarkAllNotificationsRead() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => notificationService.markAllAsRead(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: NOTIFICATION_KEYS.all });
      toast.success("All notifications marked as read");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });
}
