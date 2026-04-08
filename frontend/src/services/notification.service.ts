import { api } from '@/lib/api';

export type UserRole = 'student' | 'lecturer' | 'advisor' | 'staff' | 'admin';

export interface Notification {
  id: number;
  sender_name?: string | null;
  title: string;
  content: string;
  notification_type?: string | null;
  is_read: boolean;
  created_at: string;
  recipient_count?: number | null;
}

export interface SendNotificationPayload {
  title: string;
  content: string;
  notification_type?: string;
  target_role: UserRole;
  recipient_ids?: number[];
  send_email?: boolean;
}

export const notificationService = {
  async getNotifications(unreadOnly?: boolean): Promise<Notification[]> {
    return api.get<Notification[]>('/notifications', unreadOnly ? { unread_only: unreadOnly } : undefined);
  },

  async getSentNotifications(): Promise<Notification[]> {
    return api.get<Notification[]>('/notifications/sent');
  },

  async sendNotification(payload: SendNotificationPayload): Promise<{ message: string }> {
    return api.post('/notifications/send', payload);
  },

  async markAsRead(notificationId: number): Promise<{ message: string }> {
    return api.post(`/notifications/${notificationId}/read`, {});
  },

  async markAllRead(): Promise<{ message: string; count: number }> {
    return api.post('/notifications/mark-all-read', {});
  },

  async updateNotification(notificationId: number, data: { title: string; content: string }): Promise<{ message: string }> {
    return api.patch(`/notifications/${notificationId}`, data);
  },

  async deleteNotification(notificationId: number): Promise<{ message: string }> {
    return api.delete(`/notifications/${notificationId}`);
  },
};
