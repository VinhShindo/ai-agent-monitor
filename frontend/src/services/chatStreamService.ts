const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

export interface ChatImageAttachment {
  name: string;
  mime_type: string;
  data_url: string;
}

export interface ReActStreamEvent {
  type: 'start' | 'routing' | 'iteration_start' | 'thought' | 'action' | 'observation' | 'answer' | 'error';
  session_id?: number;
  content?: string;
  content_full?: string;
  tool?: string;
  input?: any;
  iteration?: number;
  max_iterations?: number;
  agent?: string;
  profile?: any;
  mode?: string;
  is_error?: boolean;
  message?: string;
  total_steps?: number;
}

export class ChatStreamService {
  /**
   * Stream chat response with ReAct process visualization
   */
  static async streamChat(
    message: string,
    onEvent: (event: ReActStreamEvent) => void,
    onComplete: () => void,
    onError: (error: Error) => void,
    sessionId?: number,
    preferredAgent?: string,
    modelPreference: 'fast' | 'deep' = 'fast',
    imageAttachments?: ChatImageAttachment[],
    endpoint: string = '/students/ai-advisor/chat/stream',
  ): Promise<void> {
    const token = localStorage.getItem('access_token');
    if (!token) {
      onError(new Error('Vui lòng đăng nhập lại'));
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          message,
          session_id: sessionId,
          preferred_agent: preferredAgent,
          model_preference: modelPreference,
          image_attachments: imageAttachments && imageAttachments.length ? imageAttachments : undefined,
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Có lỗi xảy ra khi gửi tin nhắn');
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('Không thể đọc stream');
      }

      const decoder = new TextDecoder();
      let buffer = '';

      try {
        while (true) {
          const { done, value } = await reader.read();

          if (done) {
            onComplete();
            break;
          }

          // Decode chunk and add to buffer
          buffer += decoder.decode(value, { stream: true });

          // Process complete SSE messages
          const lines = buffer.split('\n');
          buffer = lines.pop() || ''; // Keep incomplete line in buffer

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                onEvent(data as ReActStreamEvent);
              } catch (parseError) {
                console.error('Failed to parse SSE event:', line, parseError);
              }
            }
          }
        }
      } finally {
        reader.releaseLock();
      }
    } catch (error) {
      console.error('Stream error:', error);
      onError(error as Error);
    }
  }

  /**
   * Cancel an ongoing stream (if needed)
   */
  static cancelStream(controller: AbortController) {
    controller.abort();
  }
}

export default ChatStreamService;
