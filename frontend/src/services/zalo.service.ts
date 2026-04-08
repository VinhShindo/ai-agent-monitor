/**
 * Zalo Management Service
 * Handles all Zalo-related API calls for lecturers
 */
import { api } from '@/lib/api';

export interface ZaloGroup {
  id: number;
  zalo_group_id: string;
  name: string;
  course_code: string | null;
  class_code: string;
  description: string | null;
  is_active: boolean;
  member_count: number;
  created_at: string;
}

export interface ZaloMember {
  id: number;
  student_code: string;
  full_name: string;
  zalo_phone: string | null;
  role: string;
  joined_at: string;
}

export interface ZaloMessage {
  id: number;
  sender_name: string;
  content: string;
  message_type: string;
  is_from_student: boolean;
  created_at: string;
}

export interface ZaloEvent {
  id: number;
  title: string;
  event_type: 'schedule' | 'deadline' | 'exam' | 'meeting';
  event_date: string;
  event_time: string | null;
  description: string | null;
  remind_before_minutes?: number;
  recurrence?: string;
  created_at: string;
}

export interface ZaloStats {
  total_groups: number;
  total_members: number;
  total_messages: number;
  upcoming_events: number;
}

export interface SendMessageRequest {
  message: string;
}

export interface CreateEventRequest {
  title: string;
  event_type: 'schedule' | 'deadline' | 'exam' | 'meeting';
  event_date: string;
  event_time?: string;
  description?: string;
  remind_before_days?: number;
}

class ZaloService {
  /**
   * Get all Zalo groups for the current lecturer
   */
  async getGroups(): Promise<ZaloGroup[]> {
    console.log('Calling API: /lecturers/zalo/groups');
    try {
      const response = await api.get('/lecturers/zalo/groups');
      console.log('API Response:', response);
      // API returns array directly, not wrapped in { data: [...] }
      return response as any;
    } catch (error) {
      console.error('API Error:', error);
      throw error;
    }
  }

  /**
   * Get detailed information about a specific group
   */
  async getGroupDetail(groupId: number): Promise<ZaloGroup> {
    const response = await api.get(`/lecturers/zalo/groups/${groupId}`);
    return response as any;
  }

  /**
   * Get all members of a group
   */
  async getGroupMembers(groupId: number): Promise<ZaloMember[]> {
    const response = await api.get(`/lecturers/zalo/groups/${groupId}/members`);
    return response as any;
  }

  /**
   * Get message history of a group
   */
  async getGroupMessages(
    groupId: number,
    limit: number = 50,
    offset: number = 0
  ): Promise<ZaloMessage[]> {
    const response = await api.get(`/lecturers/zalo/groups/${groupId}/messages`, {
      params: { limit, offset }
    });
    return response as any;
  }

  /**
   * Send a message to a group
   */
  async sendMessage(groupId: number, message: string): Promise<{ success: boolean; message_id: number }> {
    const response = await api.post(`/lecturers/zalo/groups/${groupId}/messages`, {
      message
    });
    return response as any;
  }

  /**
   * Get events/deadlines for a group
   */
  async getGroupEvents(groupId: number, upcomingOnly: boolean = true): Promise<ZaloEvent[]> {
    const response = await api.get(`/lecturers/zalo/groups/${groupId}/events`, {
      params: { upcoming_only: upcomingOnly }
    });
    return response as any;
  }

  /**
   * Create a new event/deadline for a group
   */
  async createEvent(groupId: number, event: CreateEventRequest): Promise<{ success: boolean; event_id: number }> {
    const response = await api.post(`/lecturers/zalo/groups/${groupId}/events`, event);
    return response as any;
  }

  /**
   * Get overall Zalo statistics
   */
  async getStats(): Promise<ZaloStats> {
    const response = await api.get('/lecturers/zalo/stats');
    return response as any;
  }

  /**
   * Scan group messages for events using AI
   */
  async scanGroupForEvents(groupId: number): Promise<{ success: boolean; events_found: number; events: any[] }> {
    const response = await api.post(`/lecturers/zalo/groups/${groupId}/scan-events`);
    return response as any;
  }

  /**
   * Delete an event from a group
   */
  async deleteEvent(groupId: number, eventId: number): Promise<{ success: boolean; message: string }> {
    const response = await api.delete(`/lecturers/zalo/groups/${groupId}/events/${eventId}`);
    return response as any;
  }

  /**
   * Manually send pending reminders
   */
  async sendPendingReminders(): Promise<{ success: boolean; reminders_created: number; reminders_sent: number }> {
    const response = await api.post('/lecturers/zalo/send-reminders');
    return response as any;
  }
}

export const zaloService = new ZaloService();
export default zaloService;
