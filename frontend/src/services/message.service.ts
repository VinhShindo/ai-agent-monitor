import { api } from '@/lib/api';

export interface DirectMessage {
  id: number;
  sender_id: number;
  sender_name: string;
  recipient_id: number;
  content: string;
  is_read: boolean;
  created_at: string;
}

export interface Conversation {
  partner_user_id: number;
  partner_name: string;
  partner_role: string | null;
  last_message: string | null;
  last_message_at: string | null;
  unread_count: number;
}

export const messageService = {
  async getConversations(): Promise<Conversation[]> {
    return api.get('/messages');
  },

  async getMessages(partnerUserId: number, skip = 0, limit = 50): Promise<DirectMessage[]> {
    return api.get(`/messages/${partnerUserId}`, { skip, limit });
  },

  async sendMessage(partnerUserId: number, content: string): Promise<DirectMessage> {
    return api.post(`/messages/${partnerUserId}`, { content });
  },
};
