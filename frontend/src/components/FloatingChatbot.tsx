import { useState, useRef, useEffect, KeyboardEvent } from 'react';
import { Bot, X, Send, Loader2, ChevronDown, Minimize2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/contexts/AuthContext';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';
const STREAM_ENDPOINT = '/ai/chat/stream';

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  streaming?: boolean;
}

export function FloatingChatbot() {
  const { isAuthenticated } = useAuth();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [minimized, setMinimized] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const msgIdRef = useRef(0);

  // Scroll to bottom on new messages
  useEffect(() => {
    if (open && !minimized) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, open, minimized]);

  // Focus input when opening
  useEffect(() => {
    if (open && !minimized) {
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [open, minimized]);

  if (!isAuthenticated) return null;

  const sendMessage = async () => {
    const text = input.trim();
    if (!text || streaming) return;

    const token = localStorage.getItem('access_token');
    if (!token) return;

    // Add user message
    const userMsgId = ++msgIdRef.current;
    setMessages(prev => [...prev, { id: userMsgId, role: 'user', content: text }]);
    setInput('');
    setStreaming(true);

    // Add placeholder assistant message
    const asstMsgId = ++msgIdRef.current;
    setMessages(prev => [...prev, { id: asstMsgId, role: 'assistant', content: '', streaming: true }]);

    try {
      const response = await fetch(`${API_BASE_URL}${STREAM_ENDPOINT}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ message: text, model_preference: 'fast' }),
      });

      if (!response.ok) {
        throw new Error('Lỗi kết nối. Vui lòng thử lại.');
      }

      const reader = response.body?.getReader();
      if (!reader) throw new Error('Không đọc được stream');

      const decoder = new TextDecoder();
      let buffer = '';
      let accumulated = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const raw = line.slice(6).trim();
          if (!raw || raw === '[DONE]') continue;
          try {
            const event = JSON.parse(raw);
            if (event.type === 'answer') {
              accumulated = event.content_full || event.content || accumulated;
              setMessages(prev =>
                prev.map(m => m.id === asstMsgId ? { ...m, content: accumulated } : m)
              );
            } else if (event.type === 'thought' || event.type === 'action') {
              // Show brief status while thinking
              setMessages(prev =>
                prev.map(m =>
                  m.id === asstMsgId && !accumulated
                    ? { ...m, content: '...' }
                    : m
                )
              );
            }
          } catch { /* ignore parse errors */ }
        }
      }

      // Finalize message
      setMessages(prev =>
        prev.map(m =>
          m.id === asstMsgId
            ? { ...m, streaming: false, content: accumulated || 'Không có phản hồi.' }
            : m
        )
      );
    } catch (err: unknown) {
      const errorMsg = err instanceof Error ? err.message : 'Có lỗi xảy ra.';
      setMessages(prev =>
        prev.map(m =>
          m.id === asstMsgId
            ? { ...m, streaming: false, content: `Lỗi: ${errorMsg}` }
            : m
        )
      );
    } finally {
      setStreaming(false);
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <>
      {/* Floating button */}
      {!open && (
        <button
          onClick={() => setOpen(true)}
          className="fixed bottom-6 right-6 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-blue-600 shadow-lg hover:bg-blue-700 active:scale-95 transition-all"
          title="AI Chatbot học vụ"
        >
          <Bot className="h-7 w-7 text-white" />
        </button>
      )}

      {/* Chat panel */}
      {open && (
        <div className="fixed bottom-6 right-6 z-50 flex flex-col rounded-2xl shadow-2xl border border-border bg-background overflow-hidden"
          style={{ width: 380, height: minimized ? 56 : 540 }}
        >
          {/* Header */}
          <div className="flex items-center gap-2 px-4 py-3 bg-blue-600 text-white shrink-0">
            <Bot className="h-5 w-5" />
            <span className="font-semibold text-sm flex-1">AI Trợ lý học vụ</span>
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7 text-white hover:bg-blue-700"
              onClick={() => setMinimized(v => !v)}
              title={minimized ? 'Mở rộng' : 'Thu nhỏ'}
            >
              {minimized ? <ChevronDown className="h-4 w-4" /> : <Minimize2 className="h-4 w-4" />}
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7 text-white hover:bg-blue-700"
              onClick={() => { setOpen(false); setMinimized(false); }}
              title="Đóng"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>

          {!minimized && (
            <>
              {/* Messages */}
              <div className="flex-1 overflow-y-auto p-3 space-y-3 text-sm">
                {messages.length === 0 && (
                  <div className="text-center text-muted-foreground py-8 space-y-2">
                    <Bot className="h-10 w-10 mx-auto opacity-40" />
                    <p className="font-medium">Xin chào! Tôi có thể giúp gì cho bạn?</p>
                    <p className="text-xs">Hỏi về điểm số, lịch học, học phí, chương trình đào tạo...</p>
                  </div>
                )}
                {messages.map(msg => (
                  <div
                    key={msg.id}
                    className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-[80%] rounded-2xl px-3 py-2 text-sm leading-relaxed whitespace-pre-wrap break-words ${
                        msg.role === 'user'
                          ? 'bg-blue-600 text-white rounded-br-md'
                          : 'bg-muted text-foreground rounded-bl-md'
                      }`}
                    >
                      {msg.content === '' && msg.streaming ? (
                        <span className="flex items-center gap-1 text-muted-foreground text-xs">
                          <Loader2 className="h-3 w-3 animate-spin" />
                          Đang suy nghĩ...
                        </span>
                      ) : (
                        msg.content
                      )}
                    </div>
                  </div>
                ))}
                <div ref={messagesEndRef} />
              </div>

              {/* Input */}
              <div className="border-t p-2 flex gap-2 items-end bg-background shrink-0">
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Nhập câu hỏi... (Enter để gửi)"
                  disabled={streaming}
                  rows={1}
                  className="flex-1 resize-none rounded-xl border border-input bg-transparent px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:opacity-50 min-h-[36px] max-h-[100px]"
                  style={{ fieldSizing: 'content' } as React.CSSProperties}
                />
                <Button
                  size="icon"
                  className="h-9 w-9 rounded-xl bg-blue-600 hover:bg-blue-700 shrink-0"
                  onClick={sendMessage}
                  disabled={!input.trim() || streaming}
                >
                  {streaming
                    ? <Loader2 className="h-4 w-4 animate-spin text-white" />
                    : <Send className="h-4 w-4 text-white" />
                  }
                </Button>
              </div>
            </>
          )}
        </div>
      )}
    </>
  );
}
