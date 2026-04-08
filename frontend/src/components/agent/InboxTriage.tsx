import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
    Inbox, Mail, MessageSquare, AlertCircle,
    Star, Archive, ChevronRight, Sparkles,
    Clock, User, CheckCircle2, Filter,
    Bell, BookOpen, HelpCircle, Flag
} from 'lucide-react';
import { useState, useMemo } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type MessageCategory = 'question' | 'request' | 'complaint' | 'feedback' | 'urgent' | 'info';
export type MessagePriority = 'critical' | 'high' | 'normal' | 'low';

export interface InboxMessage {
    id: string;
    from: string;
    fromRole: 'student' | 'lecturer' | 'admin' | 'system';
    subject: string;
    preview: string;
    category: MessageCategory;
    priority: MessagePriority;
    receivedAt: string;
    isRead: boolean;
    isStarred: boolean;
    isArchived: boolean;
    aiSummary?: string;
    suggestedReply?: string;
    relatedCourse?: string;
}

interface InboxTriageProps {
    messages: InboxMessage[];
    onRead?: (id: string) => void;
    onStar?: (id: string) => void;
    onArchive?: (id: string) => void;
    onReply?: (id: string, reply: string) => void;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const categoryConfig: Record<MessageCategory, { label: string; color: string; icon: typeof HelpCircle }> = {
    question: { label: 'Câu hỏi', color: 'text-blue-600', icon: HelpCircle },
    request: { label: 'Yêu cầu', color: 'text-violet-600', icon: Mail },
    complaint: { label: 'Phản ánh', color: 'text-red-600', icon: AlertCircle },
    feedback: { label: 'Phản hồi', color: 'text-emerald-600', icon: MessageSquare },
    urgent: { label: 'Khẩn cấp', color: 'text-red-700', icon: Flag },
    info: { label: 'Thông tin', color: 'text-slate-600', icon: Bell },
};

const priorityConfig: Record<MessagePriority, { label: string; color: string; bg: string }> = {
    critical: { label: 'Khẩn', color: 'text-red-700', bg: 'bg-red-50 border-red-200' },
    high: { label: 'Cao', color: 'text-orange-700', bg: 'bg-orange-50 border-orange-200' },
    normal: { label: 'Bình thường', color: 'text-slate-600', bg: 'bg-slate-50 border-slate-200' },
    low: { label: 'Thấp', color: 'text-slate-400', bg: 'bg-slate-50 border-slate-100' },
};

// ─────────────────────────────────────────────
// Message Row
// ─────────────────────────────────────────────
function MessageRow({
    message,
    onRead,
    onStar,
    onArchive,
}: {
    message: InboxMessage;
    onRead?: () => void;
    onStar?: () => void;
    onArchive?: () => void;
}) {
    const [expanded, setExpanded] = useState(false);
    const cat = categoryConfig[message.category] || categoryConfig.info;
    const prio = priorityConfig[message.priority] || priorityConfig.normal;
    const CatIcon = cat.icon;

    return (
        <div
            className={cn(
                'p-3 rounded-lg border transition-all duration-200',
                message.isRead ? 'bg-white' : 'bg-blue-50/30 border-blue-200',
                !message.isRead && 'hover:bg-blue-50/50',
                message.priority === 'critical' && !message.isRead && 'border-red-200 bg-red-50/20'
            )}
        >
            <div className="flex items-start gap-2">
                {/* Priority & category indicator */}
                <div className="flex flex-col items-center gap-1 shrink-0 pt-0.5">
                    <div className={cn('h-6 w-6 rounded flex items-center justify-center', message.isRead ? 'bg-slate-100' : 'bg-blue-100')}>
                        <CatIcon className={cn('h-3.5 w-3.5', cat.color)} />
                    </div>
                    <button onClick={onStar} className="hover:scale-110 transition-transform">
                        <Star className={cn('h-3.5 w-3.5', message.isStarred ? 'fill-amber-500 text-amber-500' : 'text-slate-300')} />
                    </button>
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0" onClick={() => { setExpanded(!expanded); onRead?.(); }}>
                    <div className="flex items-center gap-2">
                        <span className={cn('text-xs', message.isRead ? 'text-slate-500' : 'font-semibold text-slate-900')}>
                            {message.from}
                        </span>
                        <Badge variant="outline" className={cn('text-[8px] h-3.5 px-1', prio.bg, prio.color)}>
                            {prio.label}
                        </Badge>
                        {message.relatedCourse && (
                            <code className="text-[9px] px-1 py-0.5 bg-slate-100 rounded font-mono text-slate-500">{message.relatedCourse}</code>
                        )}
                        <span className="text-[9px] text-slate-400 ml-auto shrink-0">
                            {new Date(message.receivedAt).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })}
                        </span>
                    </div>
                    <p className={cn('text-xs mt-0.5', message.isRead ? 'text-slate-600' : 'text-slate-900 font-medium')}>
                        {message.subject}
                    </p>
                    <p className="text-[10px] text-slate-400 mt-0.5 line-clamp-1">{message.preview}</p>

                    {/* Expanded: AI summary + suggested reply */}
                    {expanded && (
                        <div className="mt-2 space-y-2">
                            {message.aiSummary && (
                                <div className="flex items-start gap-1.5 p-2 rounded-md bg-indigo-50/50 border border-indigo-100">
                                    <Sparkles className="h-3 w-3 text-indigo-500 mt-0.5 shrink-0" />
                                    <div>
                                        <p className="text-[9px] font-semibold text-indigo-700">Tóm tắt AI</p>
                                        <p className="text-[10px] text-slate-600">{message.aiSummary}</p>
                                    </div>
                                </div>
                            )}
                            {message.suggestedReply && (
                                <div className="flex items-start gap-1.5 p-2 rounded-md bg-emerald-50/50 border border-emerald-100">
                                    <MessageSquare className="h-3 w-3 text-emerald-500 mt-0.5 shrink-0" />
                                    <div>
                                        <p className="text-[9px] font-semibold text-emerald-700">Gợi ý trả lời</p>
                                        <p className="text-[10px] text-slate-600">{message.suggestedReply}</p>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>

                {/* Actions */}
                <div className="flex flex-col gap-1 shrink-0">
                    {onArchive && (
                        <Button variant="ghost" size="icon" className="h-6 w-6" onClick={onArchive}>
                            <Archive className="h-3 w-3 text-slate-400" />
                        </Button>
                    )}
                    <ChevronRight className={cn(
                        'h-3.5 w-3.5 text-slate-300 mx-auto transition-transform',
                        expanded && 'rotate-90'
                    )} />
                </div>
            </div>
        </div>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function InboxTriage({
    messages,
    onRead,
    onStar,
    onArchive,
    className,
}: InboxTriageProps) {
    const [filterCat, setFilterCat] = useState<MessageCategory | 'all'>('all');
    const [showArchived, setShowArchived] = useState(false);

    const activeMessages = useMemo(() => {
        let filtered = messages.filter(m => showArchived ? m.isArchived : !m.isArchived);
        if (filterCat !== 'all') filtered = filtered.filter(m => m.category === filterCat);
        return filtered.sort((a, b) => {
            // Unread first, then critical, then by date
            if (!a.isRead && b.isRead) return -1;
            if (a.isRead && !b.isRead) return 1;
            const pOrder: Record<string, number> = { critical: 0, high: 1, normal: 2, low: 3 };
            const pDiff = (pOrder[a.priority] ?? 2) - (pOrder[b.priority] ?? 2);
            if (pDiff !== 0) return pDiff;
            return new Date(b.receivedAt).getTime() - new Date(a.receivedAt).getTime();
        });
    }, [messages, filterCat, showArchived]);

    const unreadCount = messages.filter(m => !m.isRead && !m.isArchived).length;
    const urgentCount = messages.filter(m => !m.isRead && (m.priority === 'critical' || m.priority === 'high')).length;

    return (
        <div className={cn('space-y-4', className)}>
            {/* Header */}
            <div className="flex items-start justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <Inbox className="h-4 w-4 text-indigo-500" />
                        Hộp thư AI
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                        {unreadCount} tin chưa đọc
                        {urgentCount > 0 && <span className="text-red-600"> • {urgentCount} khẩn</span>}
                    </p>
                </div>
                <Button
                    variant="outline"
                    size="sm"
                    className={cn('h-7 text-[10px] gap-1', showArchived && 'bg-slate-100')}
                    onClick={() => setShowArchived(!showArchived)}
                >
                    <Archive className="h-3 w-3" />
                    {showArchived ? 'Đang xem lưu trữ' : 'Lưu trữ'}
                </Button>
            </div>

            {/* Category filters */}
            <div className="flex gap-1.5 flex-wrap">
                <Button
                    variant={filterCat === 'all' ? 'default' : 'outline'}
                    size="sm"
                    className="h-6 text-[10px]"
                    onClick={() => setFilterCat('all')}
                >
                    Tất cả ({messages.filter(m => !m.isArchived).length})
                </Button>
                {Object.entries(categoryConfig).map(([key, conf]) => {
                    const count = messages.filter(m => m.category === key && !m.isArchived).length;
                    if (count === 0) return null;
                    const CIcon = conf.icon;
                    return (
                        <Button
                            key={key}
                            variant={filterCat === key ? 'default' : 'outline'}
                            size="sm"
                            className={cn('h-6 text-[10px] gap-1', filterCat !== key && conf.color)}
                            onClick={() => setFilterCat(key as MessageCategory)}
                        >
                            <CIcon className="h-3 w-3" />
                            {conf.label} ({count})
                        </Button>
                    );
                })}
            </div>

            {/* Messages */}
            {activeMessages.length === 0 ? (
                <Card>
                    <CardContent className="py-8 text-center">
                        <CheckCircle2 className="h-10 w-10 mx-auto mb-3 text-emerald-400" />
                        <p className="text-slate-600 font-medium">Inbox trống!</p>
                        <p className="text-xs text-slate-400 mt-1">Không có tin nhắn nào trong danh mục này</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="space-y-2">
                    {activeMessages.map(msg => (
                        <MessageRow
                            key={msg.id}
                            message={msg}
                            onRead={() => onRead?.(msg.id)}
                            onStar={() => onStar?.(msg.id)}
                            onArchive={() => onArchive?.(msg.id)}
                        />
                    ))}
                </div>
            )}
        </div>
    );
}

export default InboxTriage;
