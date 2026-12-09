import { api } from "@/services/api/client";
import { ENDPOINTS } from "@/services/api/endpoints";
import type { APIResponse, PaginationQuery } from "@/types/api";
import type { NotificationItem } from "@/types/notification";

export const notificationService = {
  async getNotifications(
    params: PaginationQuery & { unread_only?: boolean } = {}
  ): Promise<APIResponse<NotificationItem[]>> {
    return api.get<NotificationItem[]>(ENDPOINTS.NOTIFICATIONS.LIST, { params });
  },

  async markAsRead(notificationId: string): Promise<NotificationItem> {
    const res = await api.patch<NotificationItem>(
      ENDPOINTS.NOTIFICATIONS.MARK_READ(notificationId)
    );
    return res.data;
  },

  async markAllAsRead(): Promise<{ marked_read: number }> {
    const res = await api.post<{ marked_read: number }>(ENDPOINTS.NOTIFICATIONS.READ_ALL);
    return res.data;
  },
};
