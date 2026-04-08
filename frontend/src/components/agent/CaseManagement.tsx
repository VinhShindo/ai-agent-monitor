import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
    FolderOpen, Clock, CheckCircle2, AlertTriangle,
    ChevronRight, Sparkles, User, Search,
    CalendarDays, MessageSquare, ArrowRight,
    Play, Pause, XCircle, Filter
} from 'lucide-react';
import { useState, useMemo } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type CaseStatus = 'open' | 'in_progress' | 'follow_up' | 'resolved' | 'closed';
export type CasePriority = 'critical' | 'high' | 'medium' | 'low';

export interface AdvisingCase {
    id: string;
    studentCode: string;
    studentName: string;
    topic: string;
    summary?: string;
    status: CaseStatus;
    priority: CasePriority;
    createdAt: string;
    updatedAt: string;
    closedAt?: string;
    sessionCount: number;
    lastSessionDate?: string;
    aiNotes?: string;
    tags: string[];
}

interface CaseManagementProps {
    cases: AdvisingCase[];
    onOpenCase?: (caseId: string) => void;
    onUpdateStatus?: (caseId: string, status: CaseStatus) => void;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const statusConfig: Record<CaseStatus, { label: string; color: string; bg: string; icon: typeof Clock }> = {
    open: { label: 'Mở', color: 'text-blue-700', bg: 'bg-blue-50 border-blue-200', icon: FolderOpen },
    in_progress: { label: 'Đang xử lý', color: 'text-amber-700', bg: 'bg-amber-50 border-amber-200', icon: Play },
    follow_up: { label: 'Theo dõi', color: 'text-violet-700', bg: 'bg-violet-50 border-violet-200', icon: Clock },
    resolved: { label: 'Hoàn tất', color: 'text-emerald-700', bg: 'bg-emerald-50 border-emerald-200', icon: CheckCircle2 },
    closed: { label: 'Đóng', color: 'text-slate-500', bg: 'bg-slate-50 border-slate-200', icon: XCircle },
};

const priorityConfig: Record<CasePriority, { label: string; dot: string }> = {
    critical: { label: 'Khẩn cấp', dot: 'bg-red-500' },
    high: { label: 'Cao', dot: 'bg-orange-500' },
    medium: { label: 'Trung bình', dot: 'bg-amber-500' },
    low: { label: 'Thấp', dot: 'bg-emerald-500' },
};

// ─────────────────────────────────────────────
// Case Card
// ─────────────────────────────────────────────
function CaseCard({
    c,
    onOpen,
    onUpdateStatus,
}: {
    c: AdvisingCase;
    onOpen?: () => void;
    onUpdateStatus?: (status: CaseStatus) => void;
}) {
    const [expanded, setExpanded] = useState(false);
    const st = statusConfig[c.status];
    const pri = priorityConfig[c.priority];
    const StIcon = st.icon;

    return (
        <Card className={cn('border-l-4 hover:shadow-sm transition-shadow', st.bg.split(' ')[0], `border-l-${pri.dot.split('-')[1]}-${pri.dot.split('-')[2]}`)}>
            <CardContent className="p-3">
                <div className="flex items-start gap-3">
                    <div className={cn('h-8 w-8 rounded-md flex items-center justify-center shrink-0', st.bg.split(' ')[0])}>
                        <StIcon className={cn('h-4 w-4', st.color)} />
                    </div>
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                            <h4 className="text-xs font-semibold text-slate-900 truncate">{c.topic}</h4>
                            <div className={cn('h-2 w-2 rounded-full shrink-0', pri.dot)} title={pri.label} />
                            <Badge variant="outline" className={cn('text-[8px] h-3.5 px-1', st.color)}>{st.label}</Badge>
                        </div>
                        <div className="flex items-center gap-2 mt-1 text-[10px] text-slate-400">
                            <span className="flex items-center gap-1">
                                <User className="h-3 w-3" />
                                {c.studentName} ({c.studentCode})
                            </span>
                            <span>•</span>
                            <span>{c.sessionCount} buổi</span>
                            <span>•</span>
                            <span>{new Date(c.updatedAt).toLocaleDateString('vi-VN')}</span>
                        </div>

                        {c.summary && (
                            <p className="text-[10px] text-slate-500 mt-1 line-clamp-1">{c.summary}</p>
                        )}

                        {/* Tags */}
                        {c.tags.length > 0 && (
                            <div className="flex gap-1 mt-1.5 flex-wrap">
                                {c.tags.map(tag => (
                                    <span key={tag} className="text-[9px] px-1.5 py-0.5 bg-slate-100 rounded-full text-slate-500">
                                        {tag}
                                    </span>
                                ))}
                            </div>
                        )}

                        {/* AI Notes */}
                        {expanded && c.aiNotes && (
                            <div className="mt-2 p-2 rounded-md bg-indigo-50/50 border border-indigo-100">
                                <div className="flex items-start gap-1.5">
                                    <Sparkles className="h-3 w-3 text-indigo-500 mt-0.5 shrink-0" />
                                    <div>
                                        <p className="text-[9px] font-semibold text-indigo-700">Ghi chú AI</p>
                                        <p className="text-[10px] text-slate-600 mt-0.5">{c.aiNotes}</p>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Actions */}
                        <div className="flex items-center gap-1.5 mt-2">
                            <button
                                className="text-[10px] text-indigo-600 hover:text-indigo-700 font-medium flex items-center gap-0.5"
                                onClick={() => setExpanded(!expanded)}
                            >
                                <ChevronRight className={cn('h-3 w-3 transition-transform', expanded && 'rotate-90')} />
                                Chi tiết
                            </button>
                            {onOpen && (
                                <Button variant="ghost" size="sm" className="h-5 text-[9px] px-2 gap-1" onClick={onOpen}>
                                    <ArrowRight className="h-3 w-3" /> Mở
                                </Button>
                            )}
                            {onUpdateStatus && c.status !== 'closed' && c.status !== 'resolved' && (
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-5 text-[9px] px-2 gap-1 text-emerald-600"
                                    onClick={() => onUpdateStatus('resolved')}
                                >
                                    <CheckCircle2 className="h-3 w-3" /> Hoàn tất
                                </Button>
                            )}
                        </div>
                    </div>
                </div>
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function CaseManagement({
    cases,
    onOpenCase,
    onUpdateStatus,
    className,
}: CaseManagementProps) {
    const [filter, setFilter] = useState<CaseStatus | 'all'>('all');
    const [searchTerm, setSearchTerm] = useState('');

    const filtered = useMemo(() => {
        let result = filter === 'all' ? cases : cases.filter(c => c.status === filter);
        if (searchTerm) {
            const term = searchTerm.toLowerCase();
            result = result.filter(c =>
                c.studentName.toLowerCase().includes(term) ||
                c.studentCode.toLowerCase().includes(term) ||
                c.topic.toLowerCase().includes(term)
            );
        }
        return result.sort((a, b) => {
            const pOrder: Record<string, number> = { critical: 0, high: 1, medium: 2, low: 3 };
            return (pOrder[a.priority] ?? 2) - (pOrder[b.priority] ?? 2);
        });
    }, [cases, filter, searchTerm]);

    const counts = useMemo(() => ({
        open: cases.filter(c => c.status === 'open').length,
        in_progress: cases.filter(c => c.status === 'in_progress').length,
        follow_up: cases.filter(c => c.status === 'follow_up').length,
        resolved: cases.filter(c => c.status === 'resolved').length,
        closed: cases.filter(c => c.status === 'closed').length,
    }), [cases]);

    return (
        <div className={cn('space-y-4', className)}>
            <div>
                <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                    <FolderOpen className="h-4 w-4 text-blue-500" />
                    Quản lý tư vấn
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">{cases.length} phiên tư vấn</p>
            </div>

            {/* Summary */}
            <div className="grid grid-cols-5 gap-2">
                {(Object.keys(statusConfig) as CaseStatus[]).map(status => {
                    const conf = statusConfig[status];
                    const Icon = conf.icon;
                    return (
                        <Card key={status} className={cn('cursor-pointer hover:shadow-sm transition-shadow', filter === status && 'ring-2 ring-indigo-300')}>
                            <CardContent className="p-2 text-center" onClick={() => setFilter(filter === status ? 'all' : status)}>
                                <Icon className={cn('h-4 w-4 mx-auto', conf.color)} />
                                <p className="text-sm font-bold text-slate-700 mt-1">{counts[status]}</p>
                                <p className="text-[9px] text-slate-400">{conf.label}</p>
                            </CardContent>
                        </Card>
                    );
                })}
            </div>

            {/* Search */}
            <div className="relative">
                <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
                <Input
                    value={searchTerm}
                    onChange={e => setSearchTerm(e.target.value)}
                    placeholder="Tìm theo tên SV, mã SV, chủ đề..."
                    className="pl-8 text-xs h-8"
                />
            </div>

            {/* Cases */}
            {filtered.length === 0 ? (
                <Card>
                    <CardContent className="py-8 text-center">
                        <FolderOpen className="h-10 w-10 mx-auto mb-3 text-slate-300" />
                        <p className="text-slate-600 font-medium">Không có phiên tư vấn nào</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="space-y-2">
                    {filtered.map(c => (
                        <CaseCard
                            key={c.id}
                            c={c}
                            onOpen={onOpenCase ? () => onOpenCase(c.id) : undefined}
                            onUpdateStatus={onUpdateStatus ? (st) => onUpdateStatus(c.id, st) : undefined}
                        />
                    ))}
                </div>
            )}
        </div>
    );
}

export default CaseManagement;
