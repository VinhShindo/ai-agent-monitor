import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Bot,
  Send,
  User,
  Sparkles,
  FileText,
  PenSquare,
  ListChecks,
  BarChart3,
  Zap,
  Brain,
  ChevronDown,
  ChevronUp,
  Wand2,
  MessageSquare,
  Lightbulb,
  History,
  Plus,
  Trash2,
} from 'lucide-react';
import { useState, useRef, useEffect } from 'react';
import { lecturerService, type AgentProfile } from '@/services';
import { ChatStreamService, type ReActStreamEvent } from '@/services/chatStreamService';
import { toast } from 'sonner';
import { ChatMarkdown } from '@/components/chat/ChatMarkdown';

type AgentKey = 'rag' | 'content' | 'assessment' | 'class_insights' | 'general';

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  agentType?: string;
  agentProfile?: AgentProfile | null;
  routingMode?: 'auto' | 'locked';
  reactTrace?: ReActStreamEvent[];
}

interface ChatSession {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

interface LoadingStageCardProps {
  icon: typeof Bot;
  title: string;
  subtitle: string;
  mode: 'thinking' | 'done';
}

function LoadingStageCard({ icon, title, subtitle, mode }: LoadingStageCardProps) {
  const isThinking = mode === 'thinking';
  const Icon = icon;
  return (
    <div className={`flex items-center gap-4 rounded-2xl border px-6 py-4 shadow-lg transition-all duration-300 ${isThinking ? 'border-violet-300 bg-gradient-to-r from-violet-50 to-purple-50' : 'border-emerald-200 bg-gradient-to-r from-emerald-50 to-teal-50'}`}>
      <div className={`h-12 w-12 rounded-xl flex items-center justify-center shadow-md ${isThinking ? 'bg-gradient-to-br from-violet-400 to-purple-500 animate-pulse text-white' : 'bg-gradient-to-br from-emerald-400 to-teal-500 text-white'}`}>
        <Icon className="h-6 w-6" />
      </div>
      <div className="flex-1">
        <p className="text-sm font-bold text-slate-800">{title}</p>
        <p className="text-xs text-slate-600 mt-0.5">{subtitle}</p>
      </div>
      {isThinking ? (
        <div className="flex gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-violet-500 animate-bounce shadow-sm" />
          <span className="w-2.5 h-2.5 rounded-full bg-purple-500 animate-bounce [animation-delay:0.15s] shadow-sm" />
          <span className="w-2.5 h-2.5 rounded-full bg-violet-400 animate-bounce [animation-delay:0.3s] shadow-sm" />
        </div>
      ) : (
        <div className="text-xs font-bold text-emerald-700 flex items-center gap-1.5">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-emerald-500 shadow-sm animate-pulse" />
          Hoàn tất
        </div>
      )}
    </div>
  );
}

type LoadingStage = 'neurocore' | 'agent' | null;

// ReAct trace event mini-viewer
function ReActTraceViewer({ events }: { events: ReActStreamEvent[] }) {
  const [expanded, setExpanded] = useState(false);
  const steps = events.filter(e => ['thought', 'action', 'observation'].includes(e.type));
  if (!steps.length) return null;
  return (
    <div className="mt-3 rounded-2xl border-2 border-violet-200 bg-gradient-to-br from-violet-50 to-purple-50 text-xs overflow-hidden shadow-md">
      <button
        className="flex w-full items-center gap-2.5 px-4 py-3 text-violet-700 font-bold hover:bg-violet-100/50 transition-colors"
        onClick={() => setExpanded(v => !v)}
      >
        <Brain className="h-4 w-4" />
        Quá trình suy luận ({steps.length} bước)
        {expanded ? <ChevronUp className="h-4 w-4 ml-auto" /> : <ChevronDown className="h-4 w-4 ml-auto" />}
      </button>
      {expanded && (
        <div className="px-4 pb-4 space-y-2 max-h-80 overflow-y-auto">
          {steps.map((ev, i) => (
            <div key={i} className={`rounded-xl px-3 py-2.5 text-xs shadow-sm border-2 ${ev.type === 'thought' ? 'bg-gradient-to-r from-amber-50 to-yellow-50 border-amber-300 text-amber-900' : ev.type === 'action' ? 'bg-gradient-to-r from-blue-50 to-cyan-50 border-blue-300 text-blue-900' : 'bg-gradient-to-r from-green-50 to-emerald-50 border-green-300 text-green-900'}`}>
              <span className="font-bold capitalize flex items-center gap-1.5">
                {ev.type === 'thought' ? <><Brain className="h-3.5 w-3.5" /> Suy nghĩ</> : ev.type === 'action' ? <><Zap className="h-3.5 w-3.5" /> Hành động: {ev.tool || ''}</> : <><Lightbulb className="h-3.5 w-3.5" /> Quan sát</>}
              </span>
              <p className="mt-1.5 whitespace-pre-wrap break-words leading-relaxed">{ev.content || (ev.type === 'action' ? JSON.stringify(ev.input || {}, null, 1) : '')}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// Live streaming event panel
function StreamingPanel({ events }: { events: ReActStreamEvent[] }) {
  const latest = events[events.length - 1];
  if (!latest) return null;
  const getLabel = () => {
    switch (latest.type) {
      case 'start': return 'Đang khởi động...';
      case 'routing': return `Routing → ${latest.profile?.display_name || latest.agent || 'Agent'}`;
      case 'iteration_start': return `Vòng lặp ${latest.iteration}/${latest.max_iterations}`;
      case 'thought': return 'Đang suy nghĩ...';
      case 'action': return `Đang thực thi: ${latest.tool || 'tool'}`;
      case 'observation': return 'Đang xử lý kết quả...';
      case 'answer': return 'Đang viết câu trả lời...';
      default: return 'Đang xử lý...';
    }
  };
  return (
    <div className="flex items-center gap-3 rounded-2xl bg-gradient-to-r from-violet-100 to-purple-100 border-2 border-violet-300 px-5 py-3.5 text-sm text-violet-800 shadow-lg">
      <Zap className="h-5 w-5 animate-pulse shrink-0 text-violet-600" />
      <span className="font-bold">{getLabel()}</span>
      <div className="flex gap-1.5 ml-auto">
        {[0, 0.15, 0.3].map((d, i) => (
          <span key={i} className="w-2 h-2 rounded-full bg-violet-600 animate-bounce shadow-sm" style={{ animationDelay: `${d}s` }} />
        ))}
      </div>
    </div>
  );
}

const suggestedQuestions = [
  { icon: FileText, text: 'Tạo đề cương chi tiết cho chương tiếp theo', gradient: 'from-blue-500 to-cyan-500' },
  { icon: BarChart3, text: 'Phân tích điểm số của lớp và gợi ý cải thiện', gradient: 'from-purple-500 to-pink-500' },
  { icon: ListChecks, text: 'Tạo bộ câu hỏi trắc nghiệm kèm đáp án', gradient: 'from-emerald-500 to-teal-500' },
  { icon: Sparkles, text: 'Soạn email nhắc nhở sinh viên làm bài tập', gradient: 'from-amber-500 to-orange-500' },
];

const agentOptions: { type: AgentKey; name: string; description: string; icon: typeof FileText; gradient: string }[] = [
  { type: 'rag', name: 'FIT-KnowBase', description: 'RAG cho giáo trình & tài liệu', icon: FileText, gradient: 'from-blue-500 to-cyan-500' },
  { type: 'content', name: 'FIT-LessonForge', description: 'Thiết kế bài giảng & hoạt động', icon: PenSquare, gradient: 'from-amber-500 to-orange-500' },
  { type: 'assessment', name: 'FIT-AssessmentLab', description: 'Sinh đề kiểm tra & rubric', icon: ListChecks, gradient: 'from-rose-500 to-pink-500' },
  { type: 'class_insights', name: 'FIT-ClassPulse', description: 'Insight lớp học theo thời gian thực', icon: BarChart3, gradient: 'from-purple-500 to-violet-500' },
  { type: 'general', name: 'Campus Buddy', description: 'Trò chuyện & trợ giúp chung', icon: Sparkles, gradient: 'from-emerald-500 to-teal-500' },
];

const getAgentBadge = (agentType?: string) => {
  const variants: Record<string, { label: string; icon: typeof FileText; gradient: string }> = {
    rag: { label: 'Tài liệu', icon: FileText, gradient: 'from-blue-500 to-cyan-500' },
    content: { label: 'Bài giảng', icon: PenSquare, gradient: 'from-amber-500 to-orange-500' },
    assessment: { label: 'Đánh giá', icon: ListChecks, gradient: 'from-rose-500 to-pink-500' },
    class_insights: { label: 'Insight lớp', icon: BarChart3, gradient: 'from-purple-500 to-violet-500' },
    general: { label: 'Trợ lý', icon: Sparkles, gradient: 'from-emerald-500 to-teal-500' },
  };
  return variants[agentType as string] || variants.general;
};

const initialMessages: Message[] = [
  {
    id: 1,
    role: 'assistant',
    content: 'Xin chào thầy/cô! Tôi là **AI Trợ giảng** của EduConnect. Tôi có thể hỗ trợ:\n\n- **Thiết kế bài giảng**: Outline, slide, hoạt động học tập\n- **Phân tích lớp học**: Tín hiệu, kết quả đánh giá, xu hướng\n- **Tạo đề kiểm tra**: Câu hỏi, rubric, ngân hàng đề thi\n- **Soạn thông báo**: Email, thông báo cho sinh viên\n- **Tư vấn giảng dạy**: Dựa trên tài liệu đã upload\n\nThầy/cô muốn bắt đầu với nhiệm vụ nào?',
    timestamp: new Date(),
  },
];

export default function LecturerAIAssistant() {
  const [messages, setMessages] = useState<Message[]>(initialMessages);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamEvents, setStreamEvents] = useState<ReActStreamEvent[]>([]);
  const [loadingStage, setLoadingStage] = useState<LoadingStage>(null);
  const [routingMode, setRoutingMode] = useState<'auto' | 'locked'>('auto');
  const [lockedAgent, setLockedAgent] = useState<AgentKey>('content');
  const [enableStreaming, setEnableStreaming] = useState(true);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState<number | null>(null);
  const [loadingSessions, setLoadingSessions] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const stageTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, streamEvents]);

  // Load sessions on mount
  useEffect(() => {
    loadSessions();
  }, []);

  const loadSessions = async () => {
    setLoadingSessions(true);
    try {
      const response = await fetch('/api/lecturers/ai-assistant/sessions', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });
      if (response.ok) {
        const data = await response.json();
        setSessions(data);
      }
    } catch (error) {
      console.error('Error loading sessions:', error);
    } finally {
      setLoadingSessions(false);
    }
  };

  const loadSessionMessages = async (sessionId: number) => {
    try {
      const response = await fetch(`/api/lecturers/ai-assistant/sessions/${sessionId}/messages`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });
      if (response.ok) {
        const data = await response.json();
        const loadedMessages: Message[] = data.map((msg: any, index: number) => ({
          id: msg.id || index,
          role: msg.role,
          content: msg.content,
          timestamp: new Date(msg.created_at),
          agentType: msg.agent_type,
          agentProfile: msg.agent_name ? { display_name: msg.agent_name, type: msg.agent_type } : null,
        }));
        setMessages(loadedMessages);
        setCurrentSessionId(sessionId);
      }
    } catch (error) {
      console.error('Error loading session messages:', error);
      toast.error('Không thể tải lịch sử chat');
    }
  };

  const deleteSession = async (sessionId: number) => {
    try {
      const response = await fetch(`/api/lecturers/ai-assistant/sessions/${sessionId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        }
      });
      if (response.ok) {
        toast.success('Đã xóa phiên chat');
        loadSessions();
        if (currentSessionId === sessionId) {
          setMessages(initialMessages);
          setCurrentSessionId(null);
        }
      }
    } catch (error) {
      console.error('Error deleting session:', error);
      toast.error('Không thể xóa phiên chat');
    }
  };

  const startNewChat = () => {
    setMessages(initialMessages);
    setCurrentSessionId(null);
    toast.success('Đã bắt đầu cuộc trò chuyện mới');
  };

  const startLoadingSequence = () => {
    setLoadingStage('neurocore');
    if (stageTimeoutRef.current) clearTimeout(stageTimeoutRef.current);
    stageTimeoutRef.current = setTimeout(() => setLoadingStage('agent'), 1200);
  };

  const resetLoadingSequence = () => {
    if (stageTimeoutRef.current) { clearTimeout(stageTimeoutRef.current); stageTimeoutRef.current = null; }
    setLoadingStage(null);
  };

  useEffect(() => () => resetLoadingSequence(), []);

  const handleSend = async (text?: string) => {
    const messageText = text || input;
    if (!messageText.trim() || isTyping) return;

    const userMessage: Message = { id: messages.length + 1, role: 'user', content: messageText, timestamp: new Date() };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsTyping(true);

    if (enableStreaming) {
      setIsStreaming(true);
      setStreamEvents([]);
      let finalAnswer = '';
      let agentInfo: AgentProfile | null = null;
      const collectedEvents: ReActStreamEvent[] = [];
      let newSessionId = currentSessionId;

      try {
        await ChatStreamService.streamChat(
          messageText,
          (event) => {
            collectedEvents.push(event);
            setStreamEvents(prev => [...prev, event]);
            if (event.type === 'routing') agentInfo = event.profile;
            if (event.type === 'answer') finalAnswer = event.content || event.content_full || '';
          },
          () => {
            setIsStreaming(false);
            setIsTyping(false);
            const aiResponse: Message = {
              id: Date.now(),
              role: 'assistant',
              content: finalAnswer || 'Đã xử lý xong.',
              timestamp: new Date(),
              agentProfile: agentInfo,
              reactTrace: collectedEvents,
            };
            setMessages(prev => [...prev, aiResponse]);
            setTimeout(() => setStreamEvents([]), 300);
            // Reload sessions after new message
            loadSessions();
          },
          (error) => {
            setIsStreaming(false);
            setIsTyping(false);
            setStreamEvents([]);
            toast.error('Không thể kết nối với AI. Vui lòng thử lại.');
            setMessages(prev => [...prev, { id: Date.now(), role: 'assistant', content: 'Xin lỗi, tôi đang gặp sự cố kỹ thuật. Vui lòng thử lại sau.', timestamp: new Date() }]);
          },
          currentSessionId, // Pass current session_id (null for new chat)
          routingMode === 'locked' ? lockedAgent : undefined,
          'fast',
          undefined,
          '/lecturers/ai-assistant/chat/stream',
        );
      } catch (error) {
        setIsStreaming(false);
        setIsTyping(false);
        setStreamEvents([]);
      }
    } else {
      startLoadingSequence();
      try {
        const response = await lecturerService.chatWithAI(messageText, routingMode === 'locked' ? lockedAgent : undefined, currentSessionId);
        const aiResponse: Message = {
          id: messages.length + 2,
          role: 'assistant',
          content: response.response,
          timestamp: new Date(),
          agentType: response.agent_type || response.agent_profile?.type,
          agentProfile: response.agent_profile,
          routingMode: response.routing_mode,
        };
        setMessages(prev => [...prev, aiResponse]);
        
        // Update session_id from response (for new chats)
        if (response.session_id && response.session_id !== currentSessionId) {
          setCurrentSessionId(response.session_id);
        }
        
        loadSessions();
      } catch {
        toast.error('Không thể kết nối với AI. Vui lòng thử lại.');
        setMessages(prev => [...prev, { id: Date.now(), role: 'assistant', content: 'Xin lỗi, tôi đang gặp sự cố kỹ thuật.', timestamp: new Date() }]);
      } finally {
        resetLoadingSequence();
        setIsTyping(false);
      }
    }
  };

  return (
    <AppLayout title="" subtitle="">
      <div className="fixed inset-0 top-16 left-0 right-0 bottom-0 flex gap-6 p-6 overflow-hidden" style={{ marginLeft: 'var(--sidebar-width, 16rem)' }}>
        {/* Chat history sidebar */}
        <div className="hidden xl:flex flex-col w-64 shrink-0 gap-4 overflow-hidden">
          <Card className="flex-1 shadow-xl border-2 border-slate-200 bg-gradient-to-br from-white to-slate-50 overflow-hidden min-h-0">
            <CardContent className="p-5 h-full flex flex-col">
              <div className="flex items-center justify-between mb-3">
                <p className="text-xs font-bold text-slate-600 uppercase tracking-wider flex items-center gap-2">
                  <History className="h-4 w-4" />
                  Lịch sử chat
                </p>
                <Button
                  size="sm"
                  variant="ghost"
                  className="h-7 w-7 p-0"
                  onClick={startNewChat}
                  title="Chat mới"
                >
                  <Plus className="h-4 w-4" />
                </Button>
              </div>
              <ScrollArea className="flex-1 -mx-1 px-1">
                {loadingSessions ? (
                  <div className="text-center py-4 text-xs text-slate-500">Đang tải...</div>
                ) : sessions.length === 0 ? (
                  <div className="text-center py-4 text-xs text-slate-500">Chưa có lịch sử</div>
                ) : (
                  <div className="space-y-2">
                    {sessions.map(session => (
                      <div
                        key={session.id}
                        className={`group relative rounded-xl px-3 py-2.5 text-xs transition-all cursor-pointer border-2 ${
                          currentSessionId === session.id
                            ? 'bg-gradient-to-r from-violet-100 to-purple-100 border-violet-300'
                            : 'bg-white border-slate-200 hover:border-slate-300 hover:bg-slate-50'
                        }`}
                        onClick={() => loadSessionMessages(session.id)}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex-1 min-w-0">
                            <p className={`font-bold truncate ${currentSessionId === session.id ? 'text-violet-900' : 'text-slate-800'}`}>
                              {session.title}
                            </p>
                            <p className={`text-[10px] mt-0.5 ${currentSessionId === session.id ? 'text-violet-700' : 'text-slate-500'}`}>
                              {session.message_count} tin nhắn
                            </p>
                            <p className={`text-[10px] ${currentSessionId === session.id ? 'text-violet-600' : 'text-slate-400'}`}>
                              {new Date(session.updated_at).toLocaleDateString('vi-VN')}
                            </p>
                          </div>
                          <Button
                            size="sm"
                            variant="ghost"
                            className="h-6 w-6 p-0 opacity-0 group-hover:opacity-100 transition-opacity"
                            onClick={(e) => {
                              e.stopPropagation();
                              if (confirm('Xóa phiên chat này?')) {
                                deleteSession(session.id);
                              }
                            }}
                          >
                            <Trash2 className="h-3 w-3 text-red-500" />
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </div>

        {/* Left sidebar: agent selector */}
        <div className="hidden lg:flex flex-col w-80 shrink-0 gap-4 overflow-hidden">
          {/* Mode selector card */}
          <Card className="shadow-xl border-2 border-slate-200 bg-gradient-to-br from-white to-slate-50">
            <CardContent className="p-5">
              <p className="text-xs font-bold text-slate-600 uppercase tracking-wider mb-3 flex items-center gap-2">
                <Wand2 className="h-4 w-4" />
                Chế độ Agent
              </p>
              <div className="grid grid-cols-2 gap-3">
                <Button
                  size="lg"
                  variant={routingMode === 'auto' ? 'default' : 'outline'}
                  className={`flex flex-col items-center gap-2 h-auto py-4 font-bold shadow-md transition-all ${routingMode === 'auto' ? 'bg-gradient-to-br from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700' : 'hover:border-violet-300'}`}
                  onClick={() => setRoutingMode('auto')}
                >
                  <Sparkles className="h-6 w-6" />
                  <span className="text-xs">Auto</span>
                </Button>
                <Button
                  size="lg"
                  variant={routingMode === 'locked' ? 'default' : 'outline'}
                  className={`flex flex-col items-center gap-2 h-auto py-4 font-bold shadow-md transition-all ${routingMode === 'locked' ? 'bg-gradient-to-br from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700' : 'hover:border-violet-300'}`}
                  onClick={() => setRoutingMode('locked')}
                >
                  <MessageSquare className="h-6 w-6" />
                  <span className="text-xs">Chọn</span>
                </Button>
              </div>
              {routingMode === 'auto' && (
                <div className="mt-4 p-4 rounded-xl bg-gradient-to-br from-violet-50 to-purple-50 border-2 border-violet-200">
                  <div className="flex items-start gap-3">
                    <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-violet-400 to-purple-500 flex items-center justify-center shrink-0">
                      <Sparkles className="h-5 w-5 text-white" />
                    </div>
                    <div>
                      <p className="text-xs font-bold text-violet-900 mb-1">Tự động thông minh</p>
                      <p className="text-[10px] text-violet-700 leading-relaxed">
                        Hệ thống sẽ tự động chọn agent phù hợp nhất dựa trên nội dung câu hỏi của bạn
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Agent list card */}
          <Card className="flex-1 shadow-xl border-2 border-slate-200 bg-gradient-to-br from-white to-slate-50 overflow-hidden min-h-0">
            <CardContent className="p-5 h-full flex flex-col">
              <p className="text-xs font-bold text-slate-600 uppercase tracking-wider mb-3 flex items-center gap-2">
                <Bot className="h-4 w-4" />
                {routingMode === 'locked' ? 'Chọn Agent' : 'Danh sách Agent'}
              </p>
              <ScrollArea className="flex-1 -mx-1 px-1">
                <div className="space-y-2.5">
                  {agentOptions.map(opt => {
                    const Icon = opt.icon;
                    const isSelected = lockedAgent === opt.type;
                    const isClickable = routingMode === 'locked';
                    return (
                      <button
                        key={opt.type}
                        onClick={() => isClickable && setLockedAgent(opt.type)}
                        disabled={!isClickable}
                        className={`w-full flex items-start gap-3 rounded-xl px-4 py-3.5 text-left text-xs transition-all shadow-md border-2 ${
                          isSelected && isClickable
                            ? `bg-gradient-to-r ${opt.gradient} text-white border-transparent scale-105`
                            : isClickable
                            ? 'bg-white hover:bg-slate-50 border-slate-200 hover:border-slate-300 hover:scale-102'
                            : 'bg-white border-slate-200 opacity-60'
                        }`}
                      >
                        <div className={`h-10 w-10 rounded-xl flex items-center justify-center shrink-0 shadow-sm ${isSelected && isClickable ? 'bg-white/20' : `bg-gradient-to-br ${opt.gradient} text-white`}`}>
                          <Icon className="h-5 w-5" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className={`font-bold text-sm ${isSelected && isClickable ? 'text-white' : 'text-slate-800'}`}>{opt.name}</div>
                          <div className={`text-[10px] leading-tight mt-1 ${isSelected && isClickable ? 'text-white/90' : 'text-slate-600'}`}>{opt.description}</div>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </ScrollArea>
            </CardContent>
          </Card>

          {/* Streaming toggle card */}
          <Card className="shadow-xl border-2 border-slate-200 bg-gradient-to-br from-white to-slate-50">
            <CardContent className="p-4">
              <label className="flex items-center gap-3 cursor-pointer group">
                <input
                  type="checkbox"
                  checked={enableStreaming}
                  onChange={e => setEnableStreaming(e.target.checked)}
                  className="rounded w-5 h-5 border-2 border-slate-300"
                />
                <div className="flex items-center gap-2 flex-1">
                  <Zap className="h-4 w-4 text-violet-600" />
                  <span className="text-xs font-bold text-slate-700 group-hover:text-slate-900 transition-colors">Streaming ReAct</span>
                </div>
              </label>
            </CardContent>
          </Card>
        </div>

        {/* Main chat area */}
        <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
          <Card className="h-full flex flex-col overflow-hidden shadow-2xl border-2 border-slate-200 bg-gradient-to-br from-white to-slate-50">
            {/* Header */}
            <div className="flex items-center gap-4 px-6 py-4 border-b-2 border-slate-200 shrink-0 bg-gradient-to-r from-violet-50 to-purple-50">
              <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center shadow-lg">
                <Bot className="h-6 w-6 text-white" />
              </div>
              <div className="flex-1">
                <p className="font-bold text-base text-slate-800">AI Trợ giảng EduConnect</p>
                <p className="text-xs text-slate-600 mt-0.5 font-medium">
                  {routingMode === 'locked'
                    ? `Agent: ${agentOptions.find(a => a.type === lockedAgent)?.name}`
                    : 'Auto-routing · Powered by Multi-Agent System'}
                </p>
              </div>
              <Badge variant="outline" className={`text-xs font-bold px-3 py-1.5 shadow-md ${enableStreaming ? 'bg-gradient-to-r from-emerald-50 to-teal-50 text-emerald-700 border-emerald-300' : 'bg-gradient-to-r from-blue-50 to-cyan-50 text-blue-700 border-blue-300'}`}>
                {enableStreaming ? <><Zap className="h-3 w-3 mr-1 inline" /> Streaming</> : <><MessageSquare className="h-3 w-3 mr-1 inline" /> Standard</>}
              </Badge>
            </div>

            {/* Messages - with fixed height and internal scroll */}
            <div className="flex-1 min-h-0 overflow-hidden">
              <ScrollArea className="h-full px-6 py-6 bg-gradient-to-br from-slate-50 to-white" ref={scrollRef as any}>
                <div className="space-y-6">
                  {messages.map(msg => (
                    <div key={msg.id} className={`flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
                      <Avatar className={`h-10 w-10 shrink-0 mt-1 shadow-lg ${msg.role === 'user' ? 'ring-2 ring-violet-300' : 'ring-2 ring-slate-300'}`}>
                        <AvatarFallback className={msg.role === 'user' ? 'bg-gradient-to-br from-violet-500 to-purple-600 text-white' : 'bg-gradient-to-br from-slate-100 to-slate-200'}>
                          {msg.role === 'user' ? <User className="h-5 w-5" /> : <Bot className="h-5 w-5 text-slate-600" />}
                        </AvatarFallback>
                      </Avatar>
                      <div className={`flex flex-col gap-2 max-w-[80%] ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                        {msg.role === 'assistant' && (msg.agentProfile || msg.agentType) && (() => {
                          const badge = getAgentBadge(msg.agentProfile?.type || msg.agentType);
                          const Icon = badge.icon;
                          return (
                            <div className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] font-bold shadow-md bg-gradient-to-r ${badge.gradient} text-white`}>
                              <Icon className="h-3.5 w-3.5" />
                              {msg.agentProfile?.display_name || badge.label}
                            </div>
                          );
                        })()}
                        <div className={`rounded-3xl px-5 py-4 text-sm shadow-lg ${msg.role === 'user' ? 'bg-gradient-to-br from-violet-500 to-purple-600 text-white rounded-tr-md' : 'bg-white border-2 border-slate-200 text-slate-800 rounded-tl-md'}`}>
                          {msg.role === 'assistant'
                            ? <ChatMarkdown content={msg.content} />
                            : <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                          }
                        </div>
                        {msg.role === 'assistant' && msg.reactTrace && msg.reactTrace.length > 0 && (
                          <ReActTraceViewer events={msg.reactTrace} />
                        )}
                        <span className="text-[10px] text-slate-500 px-2 font-medium">
                          {msg.timestamp.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                    </div>
                  ))}

                  {/* Live streaming panel */}
                  {isStreaming && streamEvents.length > 0 && (
                    <div className="flex gap-4">
                      <Avatar className="h-10 w-10 shrink-0 mt-1 shadow-lg ring-2 ring-slate-300">
                        <AvatarFallback className="bg-gradient-to-br from-slate-100 to-slate-200"><Bot className="h-5 w-5 text-slate-600" /></AvatarFallback>
                      </Avatar>
                      <div className="flex-1 max-w-[80%]">
                        <StreamingPanel events={streamEvents} />
                      </div>
                    </div>
                  )}

                  {/* Non-streaming loading */}
                  {isTyping && !isStreaming && (
                    <div className="flex gap-4">
                      <Avatar className="h-10 w-10 shrink-0 mt-1 shadow-lg ring-2 ring-slate-300">
                        <AvatarFallback className="bg-gradient-to-br from-slate-100 to-slate-200"><Bot className="h-5 w-5 text-slate-600" /></AvatarFallback>
                      </Avatar>
                      <div className="flex-1 max-w-[80%] space-y-3">
                        <LoadingStageCard icon={Brain} title="NeuroCore đang xử lý" subtitle="Phân tích câu hỏi và lựa chọn agent" mode={loadingStage === 'neurocore' ? 'thinking' : 'done'} />
                        {loadingStage === 'agent' && <LoadingStageCard icon={Zap} title="Agent đang tạo câu trả lời" subtitle="Đang soạn phản hồi chi tiết..." mode="thinking" />}
                      </div>
                    </div>
                  )}
                </div>
              </ScrollArea>
            </div>

            {/* Suggested questions - only show when at initial state */}
            {messages.length === 1 && (
              <div className="px-6 py-4 flex flex-wrap gap-3 bg-gradient-to-br from-slate-50 to-white border-t-2 border-slate-200 shrink-0">
                {suggestedQuestions.map((q, i) => {
                  const Icon = q.icon;
                  return (
                    <button
                      key={i}
                      onClick={() => handleSend(q.text)}
                      className={`flex items-center gap-2.5 rounded-2xl border-2 border-slate-200 bg-white px-4 py-3 text-xs font-medium text-slate-700 hover:border-transparent hover:text-white transition-all shadow-md hover:shadow-xl hover:bg-gradient-to-r hover:${q.gradient} hover:scale-105`}
                    >
                      <Icon className="h-4 w-4" />
                      <span>{q.text}</span>
                    </button>
                  );
                })}
              </div>
            )}

            {/* Input - fixed at bottom */}
            <div className="px-6 pb-5 pt-4 border-t-2 border-slate-200 shrink-0 bg-gradient-to-r from-violet-50 to-purple-50">
              <div className="flex gap-3">
                <Input
                  value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); } }}
                  placeholder="Nhập câu hỏi hoặc yêu cầu..."
                  disabled={isTyping}
                  className="flex-1 rounded-2xl border-2 border-slate-300 px-5 py-6 text-sm shadow-md focus:border-violet-400 focus:ring-2 focus:ring-violet-200"
                />
                <Button 
                  onClick={() => handleSend()} 
                  disabled={!input.trim() || isTyping} 
                  size="icon" 
                  className="rounded-2xl h-12 w-12 shadow-lg bg-gradient-to-br from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 transition-all hover:scale-105"
                >
                  <Send className="h-5 w-5" />
                </Button>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </AppLayout>
  );
}

