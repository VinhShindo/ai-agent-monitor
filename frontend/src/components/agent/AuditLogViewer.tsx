import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Input } from '@/components/ui/input';
import { Separator } from '@/components/ui/separator';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import {
    History, Clock, User, Bot, Settings, Search,
    ChevronRight, ChevronDown, Eye, Undo2, Copy, AlertTriangle,
    CheckCircle2, XCircle, RefreshCw, Plus, Minus, ArrowRight, Cpu
} from 'lucide-react';
import { useState } from 'react';
import { formatDistanceToNow, format } from 'date-fns';
import { vi } from 'date-fns/locale';
import { toast } from 'sonner';

export type AuditActionType =
    | 'agent_recommend'
    | 'agent_execute'
    | 'agent_undo'
    | 'create'
    | 'update'
    | 'delete'
    | 'approve'
    | 'reject'
    | 'user_override'
    | 'user_modify'
    | 'system_auto'
    | 'rule_execute';

export interface AuditLogEntry {
    id: number;
    userId?: number;
    userName?: string;
    agentType?: string;
    actorType: 'user' | 'agent' | 'system';
    actionType: AuditActionType;
    actionDescription: string;
    entityType: string;
    entityId: number;
    entityName?: string;
    beforeState?: Record<string, any>;
    afterState?: Record<string, any>;
    diff?: {
        added: Record<string, any>;
        removed: Record<string, any>;
        changed: Record<string, { from: any; to: any }>;
    };
    canUndo: boolean;
    undoneAt?: string;
    reason?: string;
    createdAt: string;
}

interface AuditLogViewerProps {
    logs: AuditLogEntry[];
    onUndo?: (logId: number) => void;
    onViewDetails?: (logId: number) => void;
    onLoadMore?: () => void;
    hasMore?: boolean;
    loading?: boolean;
    showFilters?: boolean;
    className?: string;
}

const actionTypeConfig: Record<AuditActionType, { icon: typeof History; color: string; bgColor: string; label: string }> = {
    agent_recommend: { icon: Bot, color: 'text-blue-600', bgColor: 'bg-blue-50', label: 'Agent đề xuất' },
    agent_execute: { icon: Bot, color: 'text-emerald-600', bgColor: 'bg-emerald-50', label: 'Agent thực thi' },
    agent_undo: { icon: Undo2, color: 'text-amber-600', bgColor: 'bg-amber-50', label: 'Agent hoàn tác' },
    create: { icon: Plus, color: 'text-emerald-600', bgColor: 'bg-emerald-50', label: 'Tạo mới' },
    update: { icon: RefreshCw, color: 'text-blue-600', bgColor: 'bg-blue-50', label: 'Cập nhật' },
    delete: { icon: Minus, color: 'text-red-600', bgColor: 'bg-red-50', label: 'Xóa' },
    approve: { icon: CheckCircle2, color: 'text-emerald-600', bgColor: 'bg-emerald-50', label: 'Duyệt' },
    reject: { icon: XCircle, color: 'text-red-600', bgColor: 'bg-red-50', label: 'Từ chối' },
    user_override: { icon: User, color: 'text-purple-600', bgColor: 'bg-purple-50', label: 'Người dùng ghi đè' },
    user_modify: { icon: User, color: 'text-indigo-600', bgColor: 'bg-indigo-50', label: 'Người dùng sửa' },
    system_auto: { icon: Settings, color: 'text-slate-600', bgColor: 'bg-slate-50', label: 'Hệ thống tự động' },
    rule_execute: { icon: Settings, color: 'text-orange-600', bgColor: 'bg-orange-50', label: 'Quy tắc thực thi' },
};

const actorIcons: Record<string, typeof User> = {
    user: User,
    agent: Bot,
    system: Cpu,
};

function DiffViewer({ diff }: { diff: AuditLogEntry['diff'] }) {
    if (!diff) return null;

    const hasChanges =
        Object.keys(diff.added || {}).length > 0 ||
        Object.keys(diff.removed || {}).length > 0 ||
        Object.keys(diff.changed || {}).length > 0;

    if (!hasChanges) {
        return <p className="text-xs text-slate-500 italic">Không có thay đổi</p>;
    }

    return (
        <div className="space-y-2 text-xs">
            {/* Added */}
            {Object.entries(diff.added || {}).map(([key, value]) => (
                <div key={`add-${key}`} className="flex items-start gap-2 p-2 rounded-lg bg-emerald-50 text-emerald-700">
                    <Plus className="h-3.5 w-3.5 mt-0.5 shrink-0" />
                    <div>
                        <span className="font-medium">{key}:</span>{' '}
                        <span className="font-mono">{JSON.stringify(value)}</span>
                    </div>
                </div>
            ))}

            {/* Removed */}
            {Object.entries(diff.removed || {}).map(([key, value]) => (
                <div key={`rem-${key}`} className="flex items-start gap-2 p-2 rounded-lg bg-red-50 text-red-700">
                    <Minus className="h-3.5 w-3.5 mt-0.5 shrink-0" />
                    <div>
                        <span className="font-medium">{key}:</span>{' '}
                        <span className="font-mono line-through">{JSON.stringify(value)}</span>
                    </div>
                </div>
            ))}

            {/* Changed */}
            {Object.entries(diff.changed || {}).map(([key, { from, to }]) => (
                <div key={`chg-${key}`} className="flex items-start gap-2 p-2 rounded-lg bg-blue-50 text-blue-700">
                    <ArrowRight className="h-3.5 w-3.5 mt-0.5 shrink-0" />
                    <div>
                        <span className="font-medium">{key}:</span>{' '}
                        <span className="font-mono text-red-500 line-through">{JSON.stringify(from)}</span>{' '}
                        <ArrowRight className="inline h-3 w-3" />{' '}
                        <span className="font-mono text-emerald-600">{JSON.stringify(to)}</span>
                    </div>
                </div>
            ))}
        </div>
    );
}

function AuditLogItem({
    entry,
    onUndo,
    onViewDetails,
}: {
    entry: AuditLogEntry;
    onUndo?: () => void;
    onViewDetails?: () => void;
}) {
    const [isExpanded, setIsExpanded] = useState(false);
    const config = actionTypeConfig[entry.actionType];
    const Icon = config.icon;
    const ActorIcon = actorIcons[entry.actorType] || User;

    return (
        <div
            className={cn(
                'border rounded-xl transition-all',
                entry.undoneAt && 'opacity-50 bg-slate-50',
                !entry.undoneAt && 'bg-white hover:shadow-sm'
            )}
        >
            {/* Main row */}
            <div
                className="flex items-center gap-3 p-3 cursor-pointer"
                onClick={() => setIsExpanded(!isExpanded)}
            >
                {/* Actor icon */}
                <div className="h-8 w-8 rounded-full bg-slate-100 flex items-center justify-center">
                    <ActorIcon className="h-4 w-4 text-slate-600" />
                </div>

                {/* Action icon */}
                <div className={cn('p-1.5 rounded-lg', config.bgColor)}>
                    <Icon className={cn('h-4 w-4', config.color)} />
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-slate-800 truncate">
                            {entry.actionDescription || config.label}
                        </span>
                        {entry.undoneAt && (
                            <Badge variant="outline" className="text-[9px] text-amber-600 bg-amber-50">
                                Đã hoàn tác
                            </Badge>
                        )}
                    </div>
                    <div className="flex items-center gap-2 text-[10px] text-slate-500 mt-0.5">
                        <span>{entry.entityType}:{entry.entityId}</span>
                        {entry.entityName && (
                            <>
                                <span>•</span>
                                <span className="truncate">{entry.entityName}</span>
                            </>
                        )}
                        <span>•</span>
                        <Clock className="h-3 w-3" />
                        <span>{formatDistanceToNow(new Date(entry.createdAt), { addSuffix: true, locale: vi })}</span>
                    </div>
                </div>

                {/* Actions */}
                <div className="flex items-center gap-1 shrink-0">
                    {entry.canUndo && !entry.undoneAt && onUndo && (
                        <Button
                            variant="ghost"
                            size="sm"
                            className="h-7 px-2 text-xs text-amber-600 hover:bg-amber-50"
                            onClick={(e) => {
                                e.stopPropagation();
                                onUndo();
                            }}
                        >
                            <Undo2 className="h-3.5 w-3.5 mr-1" />
                            Hoàn tác
                        </Button>
                    )}
                    {isExpanded ? (
                        <ChevronDown className="h-4 w-4 text-slate-400" />
                    ) : (
                        <ChevronRight className="h-4 w-4 text-slate-400" />
                    )}
                </div>
            </div>

            {/* Expanded details */}
            {isExpanded && (
                <div className="px-3 pb-3 pt-0 space-y-3">
                    <Separator />

                    {/* Meta info */}
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-slate-500">
                        {entry.userName && (
                            <span>
                                <User className="inline h-3 w-3 mr-1" />
                                {entry.userName}
                            </span>
                        )}
                        {entry.agentType && (
                            <span>
                                <Bot className="inline h-3 w-3 mr-1" />
                                {entry.agentType}
                            </span>
                        )}
                        <span>
                            <Clock className="inline h-3 w-3 mr-1" />
                            {format(new Date(entry.createdAt), 'dd/MM/yyyy HH:mm:ss', { locale: vi })}
                        </span>
                    </div>

                    {/* Reason */}
                    {entry.reason && (
                        <div className="p-2 rounded-lg bg-slate-50 text-xs text-slate-600">
                            <strong>Lý do:</strong> {entry.reason}
                        </div>
                    )}

                    {/* Diff */}
                    {entry.diff && (
                        <div>
                            <h5 className="text-xs font-medium text-slate-700 mb-2">Thay đổi:</h5>
                            <DiffViewer diff={entry.diff} />
                        </div>
                    )}

                    {/* Before/After states if no diff */}
                    {!entry.diff && (entry.beforeState || entry.afterState) && (
                        <div className="grid grid-cols-2 gap-3">
                            {entry.beforeState && (
                                <div>
                                    <h5 className="text-xs font-medium text-slate-700 mb-1">Trước:</h5>
                                    <pre className="text-[10px] text-slate-600 bg-slate-50 p-2 rounded-lg overflow-auto max-h-32">
                                        {JSON.stringify(entry.beforeState, null, 2)}
                                    </pre>
                                </div>
                            )}
                            {entry.afterState && (
                                <div>
                                    <h5 className="text-xs font-medium text-slate-700 mb-1">Sau:</h5>
                                    <pre className="text-[10px] text-slate-600 bg-slate-50 p-2 rounded-lg overflow-auto max-h-32">
                                        {JSON.stringify(entry.afterState, null, 2)}
                                    </pre>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

export function AuditLogViewer({
    logs,
    onUndo,
    onViewDetails,
    onLoadMore,
    hasMore = false,
    loading = false,
    showFilters = true,
    className,
}: AuditLogViewerProps) {
    const [search, setSearch] = useState('');
    const [filterActorType, setFilterActorType] = useState<'all' | 'user' | 'agent' | 'system'>('all');

    const filteredLogs = logs.filter((log) => {
        const matchesSearch =
            search === '' ||
            log.actionDescription?.toLowerCase().includes(search.toLowerCase()) ||
            log.entityName?.toLowerCase().includes(search.toLowerCase());
        const matchesActor = filterActorType === 'all' || log.actorType === filterActorType;
        return matchesSearch && matchesActor;
    });

    return (
        <Card className={className}>
            <CardHeader className="pb-3">
                <CardTitle className="text-sm flex items-center gap-2">
                    <History className="h-4 w-4" />
                    Lịch sử hoạt động
                </CardTitle>
            </CardHeader>

            {showFilters && (
                <div className="px-4 pb-3 space-y-2">
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                        <Input
                            placeholder="Tìm kiếm..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="pl-9 text-sm h-8"
                        />
                    </div>
                    <div className="flex items-center gap-2">
                        {(['all', 'user', 'agent', 'system'] as const).map((type) => (
                            <Button
                                key={type}
                                variant={filterActorType === type ? 'secondary' : 'ghost'}
                                size="sm"
                                className="text-xs h-7"
                                onClick={() => setFilterActorType(type)}
                            >
                                {type === 'all' && 'Tất cả'}
                                {type === 'user' && (
                                    <>
                                        <User className="h-3 w-3 mr-1" /> Người dùng
                                    </>
                                )}
                                {type === 'agent' && (
                                    <>
                                        <Bot className="h-3 w-3 mr-1" /> Agent
                                    </>
                                )}
                                {type === 'system' && (
                                    <>
                                        <Cpu className="h-3 w-3 mr-1" /> Hệ thống
                                    </>
                                )}
                            </Button>
                        ))}
                    </div>
                </div>
            )}

            <CardContent className="p-3 pt-0">
                <ScrollArea className="max-h-[500px]">
                    <div className="space-y-2">
                        {filteredLogs.length === 0 ? (
                            <div className="flex flex-col items-center justify-center py-8 text-center">
                                <History className="h-10 w-10 text-slate-300 mb-2" />
                                <p className="text-sm text-slate-600">Chưa có hoạt động nào</p>
                            </div>
                        ) : (
                            filteredLogs.map((log) => (
                                <AuditLogItem
                                    key={log.id}
                                    entry={log}
                                    onUndo={onUndo ? () => onUndo(log.id) : undefined}
                                    onViewDetails={onViewDetails ? () => onViewDetails(log.id) : undefined}
                                />
                            ))
                        )}
                    </div>
                </ScrollArea>

                {hasMore && onLoadMore && (
                    <Button
                        variant="ghost"
                        size="sm"
                        className="w-full mt-3 text-xs text-slate-500"
                        onClick={onLoadMore}
                        disabled={loading}
                    >
                        {loading ? (
                            <>
                                <RefreshCw className="h-3.5 w-3.5 mr-1 animate-spin" />
                                Đang tải...
                            </>
                        ) : (
                            'Xem thêm'
                        )}
                    </Button>
                )}
            </CardContent>
        </Card>
    );
}

export default AuditLogViewer;
