import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import {
  Bot,
  Send,
  User,
  Sparkles,
  BookOpen,
  Calendar,
  TrendingUp,
  FileText,
  GraduationCap,
  BarChart3,
  Clock,
  History,
  RefreshCw,
  Plus,
  Pencil,
  Target,
  CheckCircle2,
  Zap,
  Brain,
  ImagePlus,
  X,
} from 'lucide-react';
import { useState, useRef, useEffect, type ChangeEvent, type ClipboardEvent as ReactClipboardEvent } from 'react';
import {
  studentService,
  type AgentProfile,
  type ChatImageAttachment,
  type ChatHistoryMessage,
  type ChatConversationItem,
} from '@/services';
import { agentService, mapPlan } from '@/services/agent.service';
import { toast } from 'sonner';
import { useNavigate } from 'react-router-dom';
import { ChatMarkdown } from '@/components/chat/ChatMarkdown';
import { StreamingReActDisplay, ReActTraceDisplay, eventsToTrace, type ReActTrace } from '@/components/StreamingReActDisplay';
import { ChatStreamService, type ReActStreamEvent } from '@/services/chatStreamService';
import { CitationsDisplay } from '@/components/CitationsDisplay';
import type { CitationsData } from '@/services';
import GoalChips from '@/components/agent/GoalChips';
import { GoalDialog } from '@/components/agent/GoalDialog';
import type { Goal } from '@/components/agent/GoalChips';
import {
  PlanStepper,
  ActionCard,
  EvidenceDrawer,
  MemoryDrawer,
  ApprovalQueueMini,
  type Plan,
  type AgentAction,
  type Evidence,
  type AgentMemoryItem,
  type ApprovalItem
} from '@/components/agent';

type AgentKey = 'rag' | 'academic' | 'analytics' | 'schedule' | 'general';

interface TaskSummary {
  id: number;
  task_type: string;
  title: string;
  status: string;
  priority: string;
  created_at: string;
}

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  agentType?: string;
  agentProfile?: AgentProfile | null;
  systemProfile?: AgentProfile | null;
  routingMode?: 'auto' | 'locked';
  citations?: CitationsData;
  tasks?: TaskSummary[] | null;  // Tasks created in this response
  // Agent V2 Capabilities
  plan?: Plan;
  action?: AgentAction;
  evidence?: Evidence[];
  // ReAct reasoning trace for "show reasoning" button
  reactTrace?: ReActTrace;
  images?: ChatImageAttachment[];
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
    <div
      className={`flex items-center gap-4 rounded-2xl border px-5 py-4 shadow-md transition-all ${isThinking ? 'border-primary/40 bg-primary/5' : 'border-slate-200 bg-white'
        }`}
    >
      <div
        className={`h-11 w-11 rounded-xl flex items-center justify-center ${isThinking ? 'bg-primary/15 animate-pulse text-primary' : 'bg-slate-100 text-slate-500'
          }`}
      >
        <Icon className="h-5 w-5" />
      </div>
      <div className="flex-1">
        <p className="text-sm font-semibold text-slate-900">{title}</p>
        <p className="text-xs text-slate-500">{subtitle}</p>
      </div>
      {isThinking ? (
        <div className="flex gap-1">
          <span className="w-2 h-2 rounded-full bg-primary animate-bounce" />
          <span className="w-2 h-2 rounded-full bg-primary/70 animate-bounce [animation-delay:0.1s]" />
          <span className="w-2 h-2 rounded-full bg-primary/50 animate-bounce [animation-delay:0.2s]" />
        </div>
      ) : (
        <div className="text-xs font-semibold text-emerald-600 flex items-center gap-1">
          <span className="inline-block h-2 w-2 rounded-full bg-emerald-500" />
          Hoàn tất
        </div>
      )}
    </div>
  );
}

type LoadingStage = 'neurocore' | 'agent' | null;

const suggestedQuestions = [
  { icon: BookOpen, text: 'Tôi nên đăng ký môn gì cho học kỳ tới?' },
  { icon: Calendar, text: 'Làm sao để cải thiện GPA?' },
  { icon: TrendingUp, text: 'Cơ hội thực tập phù hợp với tôi?' },
  { icon: Sparkles, text: 'Lộ trình học AI/ML như thế nào?' },
];

const agentOptions: {
  type: AgentKey;
  name: string;
  description: string;
  icon: typeof FileText;
}[] = [
    { type: 'rag', name: 'FIT-KnowBase', description: 'RAG Knowledge Agent', icon: FileText },
    { type: 'academic', name: 'FIT-EduChat', description: 'Q&A and Advisory Agent', icon: GraduationCap },
    { type: 'analytics', name: 'FIT-GradeSense', description: 'Academic Analysis Agent', icon: BarChart3 },
    { type: 'schedule', name: 'FIT-Chronos', description: 'Schedule Management Agent', icon: Clock },
    { type: 'general', name: 'Campus Buddy', description: 'General conversation', icon: Sparkles },
  ];

const getAgentBadge = (agentType?: string) => {
  const agents = {
    rag: { label: 'Tài liệu', icon: FileText, color: 'bg-blue-100 text-blue-700 border-blue-300' },
    academic: { label: 'Học vụ', icon: GraduationCap, color: 'bg-green-100 text-green-700 border-green-300' },
    analytics: { label: 'Phân tích', icon: BarChart3, color: 'bg-purple-100 text-purple-700 border-purple-300' },
    schedule: { label: 'Lịch học', icon: Clock, color: 'bg-orange-100 text-orange-700 border-orange-300' },
    general: { label: 'Trò chuyện', icon: Sparkles, color: 'bg-gray-100 text-gray-700 border-gray-300' },
  };
  return agents[agentType as keyof typeof agents] || agents.general;
};

export default function StudentAIAdvisor() {
  const navigate = useNavigate();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [loadingStage, setLoadingStage] = useState<LoadingStage>(null);
  const [routingMode, setRoutingMode] = useState<'auto' | 'locked'>('auto');
  const [lockedAgent, setLockedAgent] = useState<AgentKey>('academic');
  const [modelPreference, setModelPreference] = useState<'fast' | 'deep'>('fast');
  const scrollRef = useRef<HTMLDivElement>(null);
  const stageTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [historySummary, setHistorySummary] = useState<string | null>(null);
  const [conversations, setConversations] = useState<ChatConversationItem[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<number | null>(null);
  const isLoadingHistory = useRef(false);

  // Streaming states
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamEvents, setStreamEvents] = useState<ReActStreamEvent[]>([]);
  const [enableStreaming, setEnableStreaming] = useState(true); // Toggle streaming

  // Agent V2 State
  const [showEvidence, setShowEvidence] = useState(false);
  const [showMemory, setShowMemory] = useState(false);
  const [activeEvidence, setActiveEvidence] = useState<Evidence[]>([]);

  // Agent Data State
  const [activeGoals, setActiveGoals] = useState<Goal[]>([]);
  const [pendingApprovals, setPendingApprovals] = useState<ApprovalItem[]>([]);

  const [isGoalDialogOpen, setIsGoalDialogOpen] = useState(false);
  const [editingGoal, setEditingGoal] = useState<Goal | undefined>(undefined);
  const [pendingImages, setPendingImages] = useState<ChatImageAttachment[]>([]);
  const [previewImage, setPreviewImage] = useState<ChatImageAttachment | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Data Fetching
  const fetchAgentData = async () => {
    const [goalsResult, approvalsResult] = await Promise.allSettled([
      agentService.getGoals(),
      agentService.getPendingActions()
    ]);

    if (goalsResult.status === 'fulfilled') {
      setActiveGoals(goalsResult.value);
    } else {
      console.error('Failed to fetch goals:', goalsResult.reason);
    }

    if (approvalsResult.status === 'fulfilled') {
      setPendingApprovals(approvalsResult.value);
    } else {
      // Approval queue is optional for chat UX; keep goals visible even if this fails.
      console.warn('Failed to fetch approval queue:', approvalsResult.reason);
      setPendingApprovals([]);
    }
  };

  useEffect(() => {
    fetchAgentData();
  }, []);

  const [memories, setMemories] = useState<any[]>([]);

  const readImageAsDataUrl = (file: File): Promise<string> =>
    new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ''));
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });

  const compressImageFile = async (file: File): Promise<ChatImageAttachment> => {
    const src = await readImageAsDataUrl(file);
    const img = new Image();

    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve();
      img.onerror = reject;
      img.src = src;
    });

    const maxWidth = 1280;
    const scale = Math.min(1, maxWidth / (img.width || maxWidth));
    const width = Math.max(1, Math.round(img.width * scale));
    const height = Math.max(1, Math.round(img.height * scale));

    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');

    if (!ctx) {
      return {
        name: file.name,
        mime_type: file.type || 'image/jpeg',
        data_url: src,
      };
    }

    ctx.drawImage(img, 0, 0, width, height);
    const mimeType = file.type && file.type.startsWith('image/') ? file.type : 'image/jpeg';
    const compressed = canvas.toDataURL(mimeType, 0.82);

    return {
      name: file.name,
      mime_type: mimeType,
      data_url: compressed,
    };
  };

  const handlePickImages = async (event: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files || []);
    if (!files.length) return;

    const available = Math.max(0, 3 - pendingImages.length);
    const selected = files.slice(0, available);
    if (files.length > available) {
      toast.warning('Mỗi lần chat chỉ gửi tối đa 3 ảnh');
    }

    try {
      const images = await Promise.all(selected.map(compressImageFile));
      setPendingImages(prev => [...prev, ...images]);
    } catch (err) {
      console.error('Failed to process image attachment', err);
      toast.error('Không thể xử lý ảnh đã chọn');
    } finally {
      if (event.target) event.target.value = '';
    }
  };

  const handlePasteImages = async (event: ReactClipboardEvent<HTMLInputElement>) => {
    const items = Array.from(event.clipboardData?.items || []);
    const imageFiles = items
      .filter(item => item.type.startsWith('image/'))
      .map(item => item.getAsFile())
      .filter((f): f is File => !!f);

    if (!imageFiles.length) return;

    event.preventDefault();

    const available = Math.max(0, 3 - pendingImages.length);
    const selected = imageFiles.slice(0, available);
    if (imageFiles.length > available) {
      toast.warning('Mỗi lần chat chỉ gửi tối đa 3 ảnh');
    }

    try {
      const images = await Promise.all(selected.map(compressImageFile));
      setPendingImages(prev => [...prev, ...images]);
      toast.success(`Đã dán ${images.length} ảnh từ clipboard`);
    } catch (err) {
      console.error('Failed to process pasted image', err);
      toast.error('Không thể dán ảnh từ clipboard');
    }
  };

  const removePendingImage = (index: number) => {
    setPendingImages(prev => prev.filter((_, i) => i !== index));
  };
  const fetchMemories = async () => {
    try {
      const data = await agentService.getMemories();
      setMemories(data);
    } catch (error) {
      console.error('Failed to fetch memories:', error);
    }
  };

  useEffect(() => {
    if (showMemory) {
      fetchMemories();
    }
  }, [showMemory]);

  const handleSaveGoal = async (data: Partial<Goal>) => {
    try {
      if (editingGoal) {
        await agentService.updateGoal(editingGoal.id, data);
        toast.success('Đã cập nhật mục tiêu');
      } else {
        await agentService.createGoal(data);
        toast.success('Đã tạo mục tiêu mới');
      }
      fetchAgentData();
      setIsGoalDialogOpen(false);
      setEditingGoal(undefined);
    } catch (error) {
      console.error('Failed to save goal', error);
      toast.error('Có lỗi xảy ra khi lưu mục tiêu');
    }
  };

  // Plan Handlers
  const handlePlanPause = async (id: number) => {
    try {
      const updatedPlan = await agentService.pausePlan(id);
      setMessages(prev => prev.map(m => m.plan?.id === id ? { ...m, plan: updatedPlan } : m));
      toast.success('Đã tạm dừng kế hoạch');
    } catch (e) {
      console.error('Failed to pause plan', e);
      toast.error('Không thể tạm dừng kế hoạch');
    }
  };

  const handlePlanResume = async (id: number) => {
    try {
      const updatedPlan = await agentService.resumePlan(id);
      setMessages(prev => prev.map(m => m.plan?.id === id ? { ...m, plan: updatedPlan } : m));
      toast.success('Đã tiếp tục kế hoạch');
    } catch (e) {
      console.error('Failed to resume plan', e);
      toast.error('Không thể tiếp tục kế hoạch');
    }
  };

  const handlePlanCancel = async (id: number) => {
    try {
      const updatedPlan = await agentService.cancelPlan(id);
      setMessages(prev => prev.map(m => m.plan?.id === id ? { ...m, plan: updatedPlan } : m));
      toast.success('Đã hủy kế hoạch');
    } catch (e) {
      console.error('Failed to cancel plan', e);
      toast.error('Không thể hủy kế hoạch');
    }
  };

  // Scroll to bottom on new message
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const startLoadingSequence = () => {
    setLoadingStage('neurocore');
    if (stageTimeoutRef.current) {
      clearTimeout(stageTimeoutRef.current);
    }
    stageTimeoutRef.current = setTimeout(() => {
      setLoadingStage('agent');
    }, 1200);
  };

  const resetLoadingSequence = () => {
    if (stageTimeoutRef.current) {
      clearTimeout(stageTimeoutRef.current);
      stageTimeoutRef.current = null;
    }
    setLoadingStage(null);
  };

  const loadHistory = async (sessionId: number) => {
    if (isLoadingHistory.current) return;
    isLoadingHistory.current = true;
    try {
      const history = await studentService.getAIChatHistoryBySession(sessionId);
      setActiveSessionId(history.session_id);
      setHistorySummary(history.summary || null);
      if (!history.messages.length) {
        setMessages([]);
        return;
      }
      const mapped = history.messages.map((msg, idx) => ({
        id: idx + 1,
        role: msg.role as 'user' | 'assistant',
        content: msg.content,
        timestamp: new Date(msg.created_at),
        agentType: msg.agent_type,
        agentProfile: msg.agent_type
          ? ({ type: msg.agent_type, display_name: msg.agent_name || msg.agent_type } as AgentProfile)
          : undefined,
        citations: msg.citations,
      }));
      setMessages(mapped);
    } catch (error) {
      console.error('Failed to load chat history', error);
      setMessages([]);
    } finally {
      isLoadingHistory.current = false;
    }
  };

  const fetchConversations = async (preserveActive = true, preferredSessionId?: number | null) => {
    try {
      const list = await studentService.getAIConversations();
      setConversations(list.conversations);
      const currentSessionId = preferredSessionId ?? activeSessionId;

      if (list.conversations.length === 0) {
        await startNewConversation();
        return;
      }

      if (!preserveActive || !currentSessionId) {
        const sessionId = list.conversations[0].id;
        await loadHistory(sessionId);
        return;
      }

      const stillExists = list.conversations.some(conv => conv.id === currentSessionId);
      if (!stillExists) {
        const fallbackId = list.conversations[0].id;
        await loadHistory(fallbackId);
      } else if (activeSessionId !== currentSessionId) {
        setActiveSessionId(currentSessionId);
      }
    } catch (error) {
      console.error('Failed to load conversations', error);
    }
  };

  useEffect(() => {
    let mounted = true;
    const init = async () => {
      await fetchConversations(false);
      if (!mounted) return;
    };
    init();
    return () => {
      mounted = false;
      resetLoadingSequence();
    };
  }, []);

  const startNewConversation = async () => {
    try {
      const convo = await studentService.createAIConversation();
      setConversations(prev => [convo, ...prev]);
      setActiveSessionId(convo.id);
      setMessages([]);
      setHistorySummary(null);
    } catch (error) {
      console.error('Failed to create conversation', error);
      toast.error('Không tạo được cuộc trò chuyện mới');
    }
  };

  const handleSelectConversation = async (conversation: ChatConversationItem) => {
    if (conversation.id === activeSessionId) return;
    await loadHistory(conversation.id);
  };

  const handleRenameConversation = async (conversation: ChatConversationItem) => {
    const newTitle = prompt('Đặt tên cho cuộc trò chuyện', conversation.title);
    if (!newTitle || !newTitle.trim()) return;
    try {
      const updated = await studentService.renameAIConversation(conversation.id, newTitle.trim());
      setConversations(prev =>
        prev.map(item => (item.id === updated.id ? { ...item, title: updated.title } : item))
      );
    } catch (error) {
      console.error('Rename failed', error);
      toast.error('Không thể đổi tên cuộc trò chuyện');
    }
  };

  const ensureActiveSession = async () => {
    if (activeSessionId) return activeSessionId;
    const convo = await studentService.createAIConversation();
    setConversations(prev => [convo, ...prev]);
    setActiveSessionId(convo.id);
    return convo.id;
  };

  const handleSend = async (text?: string) => {
    const messageText = (text || input).trim();
    const hasImages = pendingImages.length > 0;
    if (!messageText && !hasImages) return;

    const finalMessageText = messageText || 'Hãy phân tích nội dung trong ảnh đính kèm và tư vấn cho tôi.';
    const attachedImages = [...pendingImages];

    const sessionId = activeSessionId || (await ensureActiveSession());
    setActiveSessionId(sessionId);

    const userMessage: Message = {
      id: messages.length + 1,
      role: 'user',
      content: finalMessageText,
      timestamp: new Date(),
      images: attachedImages.length ? attachedImages : undefined,
    };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setPendingImages([]);
    setIsTyping(true);

    // Always stream when enabled — this gives us the full ReAct agent experience
    const shouldStream = enableStreaming;

    console.log('Should stream:', shouldStream, 'Message:', finalMessageText);

    if (shouldStream) {
      // Use streaming
      setIsStreaming(true);
      setStreamEvents([]);

      try {
        let finalAnswer = '';
        let agentInfo: any = null;
        let generatedPlan: Plan | undefined;
        let generatedAction: AgentAction | undefined;
        const lastToolRef = { current: '' };
        const collectedEvents: ReActStreamEvent[] = []; // local array avoids stale closure

        await ChatStreamService.streamChat(
          finalMessageText,
          // On event
          (event) => {
            console.log('Stream event:', event);
            collectedEvents.push(event);
            setStreamEvents(prev => [...prev, event]);

            // Capture routing info
            if (event.type === 'routing') {
              agentInfo = event.profile;
            }

            if (event.type === 'start' && event.session_id) {
              setActiveSessionId(event.session_id);
            }

            // Capture final answer
            if (event.type === 'answer') {
              finalAnswer = event.content || '';
            }

            if (event.type === 'action') {
              if (event.tool) {
                lastToolRef.current = event.tool;
              }
            }

            // Check for completed tool execution to refresh UI
            if (event.type === 'observation') {
              const toolName = lastToolRef.current;
              if (toolName) {
                // Capture plan from manage_plans tool
                if (toolName.includes('manage_plans')) {
                  try {
                    const planData = JSON.parse(event.content);
                    if (planData && (planData.id || planData.plan_id)) {
                      generatedPlan = mapPlan(planData);
                    }
                  } catch (e) {
                    console.error('Failed to parse plan from observation', e);
                  }
                }

                // Capture action from queue_action tool
                if (toolName.includes('queue_action')) {
                  try {
                    const actionData = JSON.parse(event.content);
                    if (actionData && actionData.success && actionData.action_id) {
                      generatedAction = {
                        id: actionData.action_id,
                        title: actionData.title || 'Hành động đề xuất',
                        description: actionData.description || actionData.message || '',
                        status: 'pending_approval' as any,
                        actionType: 'custom',
                        riskLevel: actionData.risk_level || 'medium',
                        createdAt: new Date().toISOString(),
                      } as AgentAction;
                    }
                  } catch (e) {
                    console.error('Failed to parse action from observation', e);
                  }
                }

                if (
                  toolName.includes('manage_goals') ||
                  toolName.includes('manage_plans') ||
                  toolName.includes('queue_action') ||
                  toolName.includes('create_task')
                ) {
                  console.log('Detected data modification tool, refreshing data...');
                  fetchAgentData();
                }
              }
            }
          },
          // On complete
          () => {
            console.log('Stream complete. Final answer:', finalAnswer);
            setIsStreaming(false);
            setIsTyping(false);

            if (showMemory) {
              fetchMemories();
            }

            // Build persistent trace from collected events (not stale state)
            const trace = eventsToTrace(collectedEvents) || undefined;

            // Add final message to chat with embedded trace
            const aiResponse: Message = {
              id: Date.now(),
              role: 'assistant',
              content: finalAnswer || 'Đã xử lý xong.',
              timestamp: new Date(),
              agentProfile: agentInfo,
              plan: generatedPlan,
              action: generatedAction,
              reactTrace: trace,
            };
            setMessages(prev => [...prev, aiResponse]);

            // Clear stream events after trace is captured
            setTimeout(() => {
              setStreamEvents([]);
            }, 300);

            fetchConversations(true, sessionId);
          },
          // On error
          (error) => {
            console.error('Stream error:', error);
            setIsStreaming(false);
            setIsTyping(false);
            setStreamEvents([]);
            toast.error('Không thể kết nối với AI. Vui lòng thử lại.');

            const errorMessage: Message = {
              id: Date.now(),
              role: 'assistant',
              content: 'Xin lỗi, tôi đang gặp sự cố kỹ thuật. Vui lòng thử lại sau.',
              timestamp: new Date(),
            };
            setMessages(prev => [...prev, errorMessage]);
          },
          // Optional params
          sessionId,
          routingMode === 'locked' ? lockedAgent : undefined,
          modelPreference,
          attachedImages.length ? attachedImages : undefined,
        );
      } catch (error) {
        console.error('Failed to start stream:', error);
        setIsStreaming(false);
        setIsTyping(false);
        setStreamEvents([]);
      }
    } else {
      // Use normal API call
      startLoadingSequence();

      try {
        const response = await studentService.chatWithAI(
          finalMessageText,
          routingMode === 'locked' ? lockedAgent : undefined,
          sessionId,
          modelPreference,
          attachedImages.length ? attachedImages : undefined,
        );
        const aiResponse: Message = {
          id: messages.length + 2,
          role: 'assistant',
          content: response.response,
          timestamp: new Date(),
          agentType: response.agent_type || response.agent_profile?.type,
          agentProfile: response.agent_profile,
          systemProfile: response.system_profile,
          routingMode: response.routing_mode as 'auto' | 'locked' | undefined,
          citations: response.citations,
          tasks: response.tasks || null,  // Include tasks created by agent
        };
        setMessages(prev => [...prev, aiResponse]);
        setHistorySummary(prev => prev);
        if (showMemory) {
          fetchMemories();
        }
        await fetchConversations(true, sessionId);
      } catch (error) {
        console.error('Error chatting with AI:', error);
        toast.error('Không thể kết nối với AI. Vui lòng thử lại.');
        const errorMessage: Message = {
          id: messages.length + 2,
          role: 'assistant',
          content: 'Xin lỗi, tôi đang gặp sự cố kỹ thuật. Vui lòng thử lại sau hoặc liên hệ cố vấn học tập của bạn.',
          timestamp: new Date(),
        };
        setMessages(prev => [...prev, errorMessage]);
      } finally {
        setIsTyping(false);
        resetLoadingSequence();
      }
    }
  };

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-slate-100 to-white overflow-hidden">
      <header className="shrink-0 flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4 shadow-sm">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" className="rounded-full border border-slate-200" onClick={() => navigate('/student/dashboard')}>
            <span className="text-lg">←</span>
          </Button>
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.4em] text-primary">DNU-AIMAS CORE</p>
            <h1 className="text-2xl font-semibold text-slate-900">Trung tâm tư vấn FIT Agents</h1>
            <p className="text-sm text-slate-500 hidden md:block">
              NeuroCore định tuyến đến đúng trợ lý FIT hoặc bạn có thể khóa agent để tập trung một chủ đề.
            </p>
          </div>
        </div>
        <div className="hidden items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-4 py-2 text-xs text-slate-600 lg:flex">
          <Button variant="ghost" size="sm" className="h-6 px-2 text-slate-500 hover:text-primary" onClick={() => setShowMemory(true)}>
            <History className="mr-1 h-3 w-3" /> Memory
          </Button>
          <div className="h-4 w-px bg-slate-200 mx-1" />
          <span className="inline-flex h-2 w-2 rounded-full bg-emerald-500" />
          Trạng thái: Sẵn sàng
        </div>
      </header>

      <main className="flex-1 min-h-0 w-full max-w-[1800px] mx-auto p-4 md:p-6 grid gap-4 lg:grid-cols-[360px,1fr]">
        <Card className="h-full flex flex-col rounded-3xl border border-slate-200 bg-white shadow-md overflow-hidden">
          <div className="shrink-0 p-4 border-b border-slate-100 space-y-4">
            {/* Model Selection */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="text-[10px] font-semibold uppercase tracking-[0.3em] text-slate-500">Model</p>
                <div className="flex bg-slate-100 rounded-full p-0.5">
                  <button
                    onClick={() => setModelPreference('fast')}
                    className={`px-3 py-1 rounded-full text-[10px] font-medium transition-all ${modelPreference === 'fast' ? 'bg-emerald-500 shadow-sm text-white' : 'text-slate-500 hover:text-slate-700'
                      }`}
                  >
                    <Zap className="inline mr-1 h-3 w-3" />Nhanh
                  </button>
                  <button
                    onClick={() => setModelPreference('deep')}
                    className={`px-3 py-1 rounded-full text-[10px] font-medium transition-all ${modelPreference === 'deep' ? 'bg-purple-500 shadow-sm text-white' : 'text-slate-500 hover:text-slate-700'
                      }`}
                  >
                    <Brain className="inline mr-1 h-3 w-3" />Sâu
                  </button>
                </div>
              </div>
              <h2 className="text-sm font-bold text-slate-900 leading-tight mb-1">
                {modelPreference === 'fast' ? 'Trả lời nhanh' : 'Suy nghĩ sâu'}
              </h2>
              <p className="text-xs text-slate-500">
                {modelPreference === 'fast'
                  ? 'Phản hồi tức thì (5-10s)'
                  : 'Suy luận chi tiết (30-60s)'}
              </p>
            </div>

            {/* Routing Mode */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="text-[10px] font-semibold uppercase tracking-[0.3em] text-slate-500">Routing Mode</p>
                <div className="flex bg-slate-100 rounded-full p-0.5">
                  <button
                    onClick={() => setRoutingMode('auto')}
                    className={`px-3 py-1 rounded-full text-[10px] font-medium transition-all ${routingMode === 'auto' ? 'bg-white shadow-sm text-slate-900' : 'text-slate-500 hover:text-slate-700'
                      }`}
                  >
                    Auto
                  </button>
                  <button
                    onClick={() => setRoutingMode('locked')}
                    className={`px-3 py-1 rounded-full text-[10px] font-medium transition-all ${routingMode === 'locked' ? 'bg-primary shadow-sm text-white' : 'text-slate-500 hover:text-slate-700'
                      }`}
                  >
                    Locked
                  </button>
                </div>
              </div>
              <h2 className="text-sm font-bold text-slate-900 leading-tight mb-1">
                {routingMode === 'auto' ? 'Điều phối DNU-NeuroCore' : 'Chế độ khóa Agent'}
              </h2>
              <p className="text-xs text-slate-500">
                {routingMode === 'auto'
                  ? 'Tự động chuyển câu hỏi đến agent phù hợp nhất.'
                  : 'Chọn một agent chuyên biệt để trò chuyện sâu hơn.'}
              </p>
            </div>

            {routingMode === 'locked' && (
              <ScrollArea className="h-[220px] -mx-2 px-2">
                <div className="space-y-2">
                  {agentOptions.map((option) => {
                    const Icon = option.icon;
                    const isActive = lockedAgent === option.type;
                    return (
                      <button
                        key={option.type}
                        onClick={() => setLockedAgent(option.type)}
                        className={`w-full flex items-center gap-3 rounded-xl border px-3 py-2 text-left transition-all ${isActive
                          ? 'border-primary/50 bg-primary/5 text-primary'
                          : 'border-slate-200 bg-white text-slate-700 hover:border-primary/30 hover:bg-slate-50'
                          }`}
                      >
                        <span
                          className={`shrink-0 rounded-lg p-1.5 ${isActive ? 'bg-primary/20 text-primary' : 'bg-slate-100 text-slate-500'
                            }`}
                        >
                          <Icon className="h-4 w-4" />
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="text-xs font-semibold truncate">{option.name}</p>
                          <p className="text-[10px] text-slate-500 truncate">{option.description}</p>
                        </div>
                        {isActive && <div className="h-2 w-2 rounded-full bg-primary shrink-0" />}
                      </button>
                    );
                  })}
                </div>
              </ScrollArea>
            )}
          </div>

          {/* Active Goals with Interaction */}
          <div className="shrink-0 border-b border-slate-100 bg-white p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <Target className="h-4 w-4 text-primary" />
                Mục tiêu hiện tại
              </h3>
              <Button
                variant="ghost"
                size="sm"
                className="h-6 w-6 p-0 rounded-full hover:bg-slate-100"
                onClick={() => {
                  setEditingGoal(undefined);
                  setIsGoalDialogOpen(true);
                }}
              >
                <Plus className="h-4 w-4 text-slate-500" />
              </Button>
            </div>
            {/* Assuming isAgentLoading is a state variable, for now, hardcoding false */}
            {false ? (
              <div className="space-y-2">
                <div className="h-8 w-full animate-pulse rounded-lg bg-slate-100" />
                <div className="h-8 w-2/3 animate-pulse rounded-lg bg-slate-100" />
              </div>
            ) : (
              <GoalChips
                goals={activeGoals}
                onAddGoal={() => {
                  setEditingGoal(undefined);
                  setIsGoalDialogOpen(true);
                }}
                onEditGoal={(goal) => {
                  setEditingGoal(goal);
                  setIsGoalDialogOpen(true);
                }}
              />
            )}
          </div>

          {/* Agent Approval Queue Component */}
          <div className="shrink-0 border-b border-slate-100 bg-white p-4">
            <ApprovalQueueMini
              items={pendingApprovals}
              onQuickApprove={async (id) => {
                try {
                  await agentService.approveAction(id);
                  fetchAgentData();
                  toast.success('Đã duyệt hành động');
                } catch (e) {
                  console.error('Failed to approve', e);
                }
              }}
              onQuickReject={async (id) => {
                try {
                  await agentService.rejectAction(id);
                  fetchAgentData();
                  toast.success('Đã từ chối hành động');
                } catch (e) {
                  console.error('Failed to reject', e);
                }
              }}
            />
          </div>

          <div className="shrink-0 flex items-center justify-between border-b border-slate-100 px-5 py-3 bg-slate-50/50">
            <div>
              <p className="text-[10px] font-semibold uppercase tracking-[0.3em] text-slate-500">Danh sách</p>
              <h3 className="text-sm font-semibold text-slate-900">Nhật ký</h3>
            </div>
            <div className="flex gap-1.5">
              <Button variant="ghost" size="icon" className="h-7 w-7 rounded-full" onClick={() => fetchConversations()}>
                <RefreshCw className="h-3.5 w-3.5" />
              </Button>
              <Button variant="default" size="icon" className="h-7 w-7 rounded-full bg-primary text-white" onClick={startNewConversation}>
                <Plus className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
          <ScrollArea className="flex-1">
            <div className="space-y-2 p-3">
              {conversations.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-200 bg-slate-50 p-4 text-center text-sm text-slate-500">
                  Chưa có lịch sử nào. Hãy bắt đầu trò chuyện mới.
                </div>
              ) : (
                conversations.map((item) => {
                  const isActive = activeSessionId === item.id;
                  return (
                    <div
                      key={item.id}
                      onClick={() => handleSelectConversation(item)}
                      className={`flex w-full flex-col gap-1 rounded-2xl border px-4 py-3 cursor-pointer transition ${isActive ? 'border-primary bg-primary/5 text-primary' : 'border-slate-200 hover:border-primary/40'
                        }`}
                    >
                      <div className="flex items-center justify-between text-sm font-semibold">
                        <span className="truncate">{item.title || 'Cuộc trò chuyện'}</span>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleRenameConversation(item);
                          }}
                          className="rounded-full p-1 text-xs text-slate-400 hover:text-primary"
                        >
                          <Pencil className="h-3 w-3" />
                        </button>
                      </div>
                      {item.preview && (
                        <p className="text-xs text-slate-500 line-clamp-1">
                          {item.preview}
                        </p>
                      )}
                      {item.last_activity_at && (
                        <p className="text-[11px] text-slate-400">
                          {new Date(item.last_activity_at).toLocaleString('vi-VN', {
                            hour: '2-digit',
                            minute: '2-digit',
                            day: '2-digit',
                            month: '2-digit',
                          })}
                        </p>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </ScrollArea>
        </Card>

        <Card className="h-full flex flex-col rounded-3xl border border-slate-200 bg-white shadow-md overflow-hidden relative">
          {/* Goal Chips Header */}
          <div className="shrink-0 border-b border-slate-100 bg-slate-50/30 px-6 py-3">
            <GoalChips goals={activeGoals} />
          </div>

          <ScrollArea className="flex-1 p-4 md:p-6" ref={scrollRef}>
            <div className="space-y-6">
              {messages.length === 0 && !loadingStage ? (
                <div className="flex flex-col items-center justify-center h-full py-10 text-center gap-8">
                  <div className="space-y-2">
                    <div className="inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10 text-primary mb-4">
                      <Sparkles className="h-8 w-8" />
                    </div>
                    <h3 className="text-xl font-semibold text-slate-900">
                      Chào bạn! Tôi là trợ lý ảo FIT
                    </h3>
                    <p className="text-sm text-slate-500 max-w-md mx-auto">
                      Tôi có thể giúp bạn giải đáp thắc mắc về học tập, định hướng nghề nghiệp và các vấn đề khác tại khoa CNTT.
                    </p>
                  </div>

                  <div className="grid gap-3 w-full max-w-lg">
                    {suggestedQuestions.map((q, i) => {
                      const Icon = q.icon;
                      return (
                        <button
                          key={i}
                          onClick={() => handleSend(q.text)}
                          className="flex items-center gap-4 rounded-xl border border-slate-200 bg-white p-4 text-left transition hover:border-primary hover:bg-primary/5 hover:text-primary"
                        >
                          <span className="rounded-lg bg-slate-100 p-2 text-slate-600 group-hover:bg-white group-hover:text-primary">
                            <Icon className="h-5 w-5" />
                          </span>
                          <span className="text-sm font-medium">{q.text}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <>
                  {messages.map((message) => (
                    <div
                      key={message.id}
                      className={`flex gap-4 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
                    >
                      <Avatar className="h-10 w-10 border border-slate-100 bg-slate-50 shrink-0">
                        <AvatarFallback className="bg-transparent text-slate-600">
                          {message.role === 'assistant' ? (
                            <Bot className="h-5 w-5" />
                          ) : (
                            <User className="h-5 w-5" />
                          )}
                        </AvatarFallback>
                      </Avatar>
                      <div className={`flex flex-col gap-2 w-full max-w-[90%] lg:max-w-3xl ${message.role === 'user' ? 'items-end' : 'items-start'}`}>
                        {message.role === 'assistant' && (
                          <div className="flex flex-col gap-1.5">
                            {message.routingMode && (
                              <span className="text-[10px] font-semibold uppercase tracking-[0.25em] text-slate-400">
                                {message.routingMode === 'locked' ? 'LOCKED AGENT' : 'AUTO ROUTED'}
                              </span>
                            )}
                            {(message.agentProfile?.display_name || message.agentType) && (() => {
                              const badge = getAgentBadge(message.agentProfile?.type || message.agentType);
                              const Icon = badge.icon;
                              return (
                                <Badge
                                  variant="outline"
                                  className={`w-fit rounded-full px-3 py-1 text-[11px] ${badge.color}`}
                                >
                                  <Icon className="mr-1.5 h-3.5 w-3.5" />
                                  {message.agentProfile?.display_name || badge.label}
                                </Badge>
                              );
                            })()}
                          </div>
                        )}

                        <div
                          className={`rounded-2xl px-5 py-3.5 text-[15px] leading-relaxed shadow-sm w-fit ${message.role === 'user'
                            ? 'bg-primary text-white border border-primary rounded-tr-none'
                            : 'bg-white text-slate-800 border border-slate-200 rounded-tl-none'
                            }`}
                        >
                          <ChatMarkdown content={message.content} variant={message.role} />

                          {message.role === 'user' && message.images && message.images.length > 0 && (
                            <div className="mt-3 grid grid-cols-3 gap-2">
                              {message.images.map((img, idx) => (
                                <button
                                  type="button"
                                  key={`${img.name}-${idx}`}
                                  onClick={() => setPreviewImage(img)}
                                  className="block"
                                >
                                  <img
                                    src={img.data_url}
                                    alt={img.name}
                                    className="h-20 w-full rounded-lg border border-white/30 object-cover"
                                  />
                                </button>
                              ))}
                            </div>
                          )}

                          {/* Citations Display */}
                          {message.role === 'assistant' && message.citations && (
                            <div className="mt-4">
                              <CitationsDisplay citationsData={message.citations} compact />
                            </div>
                          )}
                        </div>

                        {/* Tasks Display */}
                        {message.role === 'assistant' && message.tasks && message.tasks.length > 0 && (
                          <div className="mt-3 space-y-2 w-full max-w-full">
                            <p className="text-xs font-semibold text-slate-500 px-1"><CheckCircle2 className="inline h-3.5 w-3.5 mr-1 text-emerald-600" />Các task đã tạo:</p>
                            {message.tasks.map((task) => (
                              <div
                                key={task.id}
                                className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 shadow-sm hover:shadow-md transition-shadow"
                              >
                                <div className="flex items-start gap-3">
                                  <div className="flex-1">
                                    <div className="flex items-center gap-2">
                                      <h4 className="text-sm font-semibold text-slate-900">{task.title}</h4>
                                      <Badge
                                        className={`text-[10px] h-5 ${task.priority === 'critical' ? 'bg-red-100 text-red-700' :
                                          task.priority === 'high' ? 'bg-orange-100 text-orange-700' :
                                            task.priority === 'medium' ? 'bg-blue-100 text-blue-700' :
                                              'bg-slate-100 text-slate-700'
                                          }`}
                                      >
                                        {task.priority.toUpperCase()}
                                      </Badge>
                                    </div>
                                    <p className="text-xs text-slate-600 mt-1">
                                      Loại: {task.task_type.replace(/_/g, ' ').toUpperCase()}
                                    </p>
                                    <div className="flex items-center gap-2 mt-2">
                                      <Badge
                                        variant="outline"
                                        className={`text-[10px] h-5 ${task.status === 'open' ? 'border-emerald-200 text-emerald-700 bg-emerald-50' :
                                          task.status === 'done' ? 'border-emerald-300 text-emerald-800 bg-emerald-100' :
                                            'border-slate-200 text-slate-600 bg-slate-50'
                                          }`}
                                      >
                                        {task.status.toUpperCase()}
                                      </Badge>
                                      <span className="text-[10px] text-slate-400">
                                        {new Date(task.created_at).toLocaleDateString('vi-VN')}
                                      </span>
                                    </div>
                                  </div>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}

                        {/* Agent Plan Display */}
                        {message.plan && (
                          <div className="mt-4 w-full">
                            <PlanStepper
                              plan={message.plan}
                              onPause={() => message.plan && handlePlanPause(message.plan.id)}
                              onResume={() => message.plan && handlePlanResume(message.plan.id)}
                              onCancel={() => message.plan && handlePlanCancel(message.plan.id)}
                            />
                          </div>
                        )}

                        {/* Agent Action Display */}
                        {message.action && (
                          <div className="mt-4 w-full">
                            <ActionCard
                              action={message.action}
                              onApprove={async () => {
                                try {
                                  if (message.action?.id) {
                                    await agentService.approveAction(message.action.id);
                                    fetchAgentData();
                                  }
                                } catch (e) {
                                  console.error('Failed to approve action', e);
                                }
                              }}
                              onReject={async () => {
                                try {
                                  if (message.action?.id) {
                                    await agentService.rejectAction(message.action.id);
                                    fetchAgentData();
                                  }
                                } catch (e) {
                                  console.error('Failed to reject action', e);
                                }
                              }}
                            />
                          </div>
                        )}

                        {/* Evidence Button */}
                        {(message.evidence && message.evidence.length > 0) && (
                          <div className="mt-2 flex justify-end">
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-xs text-slate-400 hover:text-primary h-6"
                              onClick={() => {
                                setActiveEvidence(message.evidence || []);
                                setShowEvidence(true);
                              }}
                            >
                              <FileText className="mr-1 h-3 w-3" />
                              Xem bằng chứng ({message.evidence.length})
                            </Button>
                          </div>
                        )}

                        {message.role === 'assistant' && (
                          <div className="px-1">
                            {message.agentProfile && (
                              <div className="text-xs text-slate-400 flex items-center gap-2">
                                <Bot className="h-4 w-4" />
                                <span className="font-medium">
                                  {message.agentProfile.display_name}
                                </span>
                              </div>
                            )}
                            {/* Show reasoning trace toggle */}
                            {message.reactTrace && (
                              <ReActTraceDisplay trace={message.reactTrace} />
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </>
              )}

              {/* Streaming ReAct Display */}
              {isStreaming && streamEvents.length > 0 && (
                <div className="w-full max-w-[90%] lg:max-w-3xl">
                  <StreamingReActDisplay
                    events={streamEvents}
                    isComplete={!isStreaming}
                  />
                </div>
              )}

              {loadingStage && (
                <div className="space-y-3 max-w-[85%]">
                  <LoadingStageCard
                    icon={Brain}
                    title="DNU-NeuroCore đang phân tích"
                    subtitle="Đầu não AIMAS nhận câu hỏi và xác định intent phù hợp..."
                    mode={loadingStage === 'neurocore' ? 'thinking' : 'done'}
                  />
                  {loadingStage === 'agent' && (
                    <LoadingStageCard
                      icon={Bot}
                      title="FIT Agents đang chuẩn bị câu trả lời"
                      subtitle="Chuyên gia FIT được kích hoạt để soạn phản hồi cá nhân hóa..."
                      mode="thinking"
                    />
                  )}
                </div>
              )}
            </div>
          </ScrollArea>
          <div className="shrink-0 border-t border-slate-100 bg-slate-50 p-4 md:p-6">
            {pendingImages.length > 0 && (
              <div className="mb-3 flex flex-wrap gap-2">
                {pendingImages.map((img, idx) => (
                  <div key={`${img.name}-${idx}`} className="relative">
                    <img src={img.data_url} alt={img.name} className="h-16 w-16 rounded-lg border border-slate-300 object-cover" />
                    <button
                      type="button"
                      onClick={() => removePendingImage(idx)}
                      className="absolute -right-1 -top-1 inline-flex h-5 w-5 items-center justify-center rounded-full bg-black/70 text-white"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ))}
              </div>
            )}

            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              multiple
              className="hidden"
              onChange={handlePickImages}
            />

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="flex gap-3"
            >
              <Button
                type="button"
                variant="outline"
                size="icon"
                className="h-12 w-12 rounded-full border-slate-200 bg-white shadow-sm shrink-0"
                onClick={() => fileInputRef.current?.click()}
                disabled={isTyping || pendingImages.length >= 3}
                title="Đính kèm ảnh"
              >
                <ImagePlus className="h-5 w-5" />
              </Button>
              <Input
                placeholder="Nhập câu hỏi hoặc đính kèm ảnh..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onPaste={handlePasteImages}
                className="flex-1 h-12 rounded-full border-slate-200 bg-white px-6 text-base shadow-sm focus-visible:ring-primary"
              />
              <Button
                type="submit"
                disabled={(!input.trim() && pendingImages.length === 0) || isTyping}
                size="icon"
                className="h-12 w-12 rounded-full bg-primary text-white shadow hover:bg-primary/90 shrink-0"
              >
                <Send className="h-5 w-5" />
              </Button>
            </form>
          </div>
        </Card>
      </main>

      {/* Drawers */}
      <EvidenceDrawer
        isOpen={showEvidence}
        onClose={() => setShowEvidence(false)}
        evidence={activeEvidence}
      />

      <GoalDialog
        open={isGoalDialogOpen}
        onOpenChange={(open) => {
          setIsGoalDialogOpen(open);
          if (!open) setEditingGoal(undefined);
        }}
        goal={editingGoal}
        onSubmit={handleSaveGoal}
      />

      <MemoryDrawer
        isOpen={showMemory}
        onClose={() => setShowMemory(false)}
        memories={memories}
        onRefresh={fetchMemories}
        onEdit={async (id, value) => {
          try {
            await agentService.updateMemory(id, value);
            toast.success('Đã cập nhật bộ nhớ');
            fetchMemories();
          } catch (e) {
            console.error('Failed to update memory', e);
            toast.error('Không thể cập nhật bộ nhớ');
          }
        }}
        onForget={async (id) => {
          try {
            await agentService.deleteMemory(id);
            toast.success('Đã xóa bộ nhớ');
            fetchMemories();
          } catch (e) {
            console.error('Failed to delete memory', e);
            toast.error('Không thể xóa bộ nhớ');
          }
        }}
        onAddMemory={async (memory) => {
          try {
            await agentService.createMemory(memory);
            toast.success('Đã thêm bộ nhớ mới');
            fetchMemories();
          } catch (e) {
            console.error('Failed to create memory', e);
            toast.error('Không thể thêm bộ nhớ');
          }
        }}
      />

      <Dialog open={!!previewImage} onOpenChange={(open) => !open && setPreviewImage(null)}>
        <DialogContent className="max-w-4xl border-slate-200 bg-white p-4 sm:p-6">
          <DialogHeader>
            <DialogTitle className="text-sm font-semibold text-slate-700">{previewImage?.name || 'Ảnh đính kèm'}</DialogTitle>
          </DialogHeader>
          {previewImage && (
            <div className="max-h-[75vh] overflow-auto rounded-xl border border-slate-200 bg-slate-50 p-2">
              <img
                src={previewImage.data_url}
                alt={previewImage.name}
                className="mx-auto h-auto max-w-full rounded-lg object-contain"
              />
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
