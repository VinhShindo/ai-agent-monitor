import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Check, X, Clock, AlertCircle, ChevronRight, Bell, Circle, Bot, User } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { vi } from 'date-fns/locale';

export type ApprovalPriority = 'low' | 'medium' | 'high' | 'critical';

export interface ApprovalItem {
    id: number;
    type: string;
    title: string;
    description?: string;
    requester: string;
    requesterType: 'agent' | 'user';
    agentType?: string;
    priority: ApprovalPriority;
    createdAt: string;
    expiresAt?: string;
    targetInfo?: string;
    impactSummary?: string;
}

interface ApprovalQueueProps {
    items: ApprovalItem[];
    onViewItem?: (id: number) => void;
    onQuickApprove?: (id: number) => void;
    onQuickReject?: (id: number) => void;
    onViewAll?: () => void;
    maxDisplay?: number;
    showHeader?: boolean;
    className?: string;
}

const priorityConfig: Record<ApprovalPriority, { color: string; bgColor: string; icon: typeof Circle; label: string }> = {
    critical: {
        color: 'text-red-600',
        bgColor: 'bg-red-50 border-red-200',
        icon: Circle,
        label: 'Khẩn cấp',
    },
    high: {
        color: 'text-orange-600',
        bgColor: 'bg-orange-50 border-orange-200',
        icon: Circle,
        label: 'Cao',
    },
    medium: {
        color: 'text-amber-600',
        bgColor: 'bg-amber-50 border-amber-200',
        icon: Circle,
        label: 'Trung bình',
    },
    low: {
        color: 'text-emerald-600',
        bgColor: 'bg-emerald-50 border-emerald-200',
        icon: Circle,
        label: 'Thấp',
    },
};

const approvalTypeLabels: Record<string, string> = {
    enrollment_change: 'Thay đổi đăng ký',
    grade_change: 'Thay đổi điểm',
    warning_send: 'Gửi cảnh báo',
    document_issue: 'Cấp tài liệu',
    schedule_change: 'Thay đổi lịch',
    policy_exception: 'Ngoại lệ quy chế',
    bulk_operation: 'Thao tác hàng loạt',
    other: 'Khác',
};

function ApprovalItemCard({
    item,
    onView,
    onApprove,
    onReject,
    compact = false,
}: {
    item: ApprovalItem;
    onView?: () => void;
    onApprove?: () => void;
    onReject?: () => void;
    compact?: boolean;
}) {
    const priorityCfg = priorityConfig[item.priority];
    const PriorityIcon = priorityCfg.icon;
    const isExpiring = item.expiresAt && new Date(item.expiresAt) < new Date(Date.now() + 24 * 60 * 60 * 1000);

    if (compact) {
        return (
            <div
                className={cn(
                    'flex items-center gap-2 p-2 rounded-lg border cursor-pointer transition-all hover:shadow-sm',
                    priorityCfg.bgColor
                )}
                onClick={onView}
            >
                <PriorityIcon className={cn('h-3 w-3 fill-current', priorityCfg.color)} />
                <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-slate-700 truncate">{item.title}</p>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                    {onApprove && (
                        <Button
                            size="sm"
                            variant="ghost"
                            className="h-6 w-6 p-0 text-emerald-600 hover:bg-emerald-100"
                            onClick={(e) => {
                                e.stopPropagation();
                                onApprove();
                            }}
                        >
                            <Check className="h-3.5 w-3.5" />
                        </Button>
                    )}
                    {onReject && (
                        <Button
                            size="sm"
                            variant="ghost"
                            className="h-6 w-6 p-0 text-red-600 hover:bg-red-100"
                            onClick={(e) => {
                                e.stopPropagation();
                                onReject();
                            }}
                        >
                            <X className="h-3.5 w-3.5" />
                        </Button>
                    )}
                </div>
            </div>
        );
    }

    return (
        <div
            className={cn(
                'p-3 rounded-xl border transition-all hover:shadow-md cursor-pointer',
                priorityCfg.bgColor
            )}
            onClick={onView}
        >
            <div className="flex items-start justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                    <PriorityIcon className={cn('h-4 w-4 fill-current', priorityCfg.color)} />
                    <Badge variant="outline" className={cn('text-[10px]', priorityCfg.color)}>
                        {approvalTypeLabels[item.type] || item.type}
                    </Badge>
                </div>
                {isExpiring && (
                    <Badge variant="outline" className="text-[10px] text-red-600 bg-red-50 border-red-200 animate-pulse">
                        <Clock className="h-2.5 w-2.5 mr-1" />
                        Sắp hết hạn
                    </Badge>
                )}
            </div>

            <h4 className="text-sm font-medium text-slate-800 mb-1">{item.title}</h4>

            {item.description && (
                <p className="text-xs text-slate-600 mb-2 line-clamp-2">{item.description}</p>
            )}

            {item.impactSummary && (
                <p className="text-[11px] text-slate-500 mb-2">
                    <AlertCircle className="inline h-3 w-3 mr-1" />
                    {item.impactSummary}
                </p>
            )}

            <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-[10px] text-slate-500">
                    <span>
                        {item.requesterType === 'agent' ? (
                            <Bot className="inline h-3 w-3 mr-1" />
                        ) : (
                            <User className="inline h-3 w-3 mr-1" />
                        )}
                        {item.requester}
                    </span>
                    <span>•</span>
                    <span>
                        {formatDistanceToNow(new Date(item.createdAt), { addSuffix: true, locale: vi })}
                    </span>
                </div>

                <div className="flex items-center gap-1">
                    {onApprove && (
                        <Button
                            size="sm"
                            className="h-7 px-2 text-xs bg-emerald-600 hover:bg-emerald-700"
                            onClick={(e) => {
                                e.stopPropagation();
                                onApprove();
                            }}
                        >
                            <Check className="h-3 w-3 mr-1" />
                            Duyệt
                        </Button>
                    )}
                    {onReject && (
                        <Button
                            size="sm"
                            variant="outline"
                            className="h-7 px-2 text-xs text-red-600 border-red-200 hover:bg-red-50"
                            onClick={(e) => {
                                e.stopPropagation();
                                onReject();
                            }}
                        >
                            <X className="h-3 w-3 mr-1" />
                            Từ chối
                        </Button>
                    )}
                </div>
            </div>
        </div>
    );
}

export function ApprovalQueue({
    items,
    onViewItem,
    onQuickApprove,
    onQuickReject,
    onViewAll,
    maxDisplay = 5,
    showHeader = true,
    className,
}: ApprovalQueueProps) {
    // Sort by priority (critical first) and then by date
    const sortedItems = [...items].sort((a, b) => {
        const priorityOrder = { critical: 0, high: 1, medium: 2, low: 3 };
        const priorityDiff = priorityOrder[a.priority] - priorityOrder[b.priority];
        if (priorityDiff !== 0) return priorityDiff;
        return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
    });

    const displayItems = sortedItems.slice(0, maxDisplay);
    const remainingCount = items.length - maxDisplay;

    // Count by priority
    const criticalCount = items.filter((i) => i.priority === 'critical').length;
    const highCount = items.filter((i) => i.priority === 'high').length;

    if (items.length === 0) {
        return (
            <Card className={className}>
                {showHeader && (
                    <CardHeader className="pb-3">
                        <CardTitle className="text-sm flex items-center gap-2">
                            <Bell className="h-4 w-4" />
                            Hàng đợi duyệt
                        </CardTitle>
                    </CardHeader>
                )}
                <CardContent>
                    <div className="flex flex-col items-center justify-center py-8 text-center">
                        <div className="h-12 w-12 rounded-full bg-emerald-50 flex items-center justify-center mb-3">
                            <Check className="h-6 w-6 text-emerald-500" />
                        </div>
                        <p className="text-sm font-medium text-slate-700">Không có mục chờ duyệt</p>
                        <p className="text-xs text-slate-500 mt-1">Tất cả yêu cầu đã được xử lý</p>
                    </div>
                </CardContent>
            </Card>
        );
    }

    return (
        <Card className={className}>
            {showHeader && (
                <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                        <CardTitle className="text-sm flex items-center gap-2">
                            <Bell className="h-4 w-4" />
                            Hàng đợi duyệt
                            <Badge variant="secondary" className="text-xs">
                                {items.length}
                            </Badge>
                        </CardTitle>
                        <div className="flex items-center gap-1">
                            {criticalCount > 0 && (
                                <Badge variant="outline" className="text-[10px] text-red-600 bg-red-50 border-red-200">
                                    {criticalCount} khẩn cấp
                                </Badge>
                            )}
                            {highCount > 0 && (
                                <Badge variant="outline" className="text-[10px] text-orange-600 bg-orange-50 border-orange-200">
                                    {highCount} ưu tiên cao
                                </Badge>
                            )}
                        </div>
                    </div>
                </CardHeader>
            )}
            <CardContent className="p-3 pt-0">
                <ScrollArea className="max-h-[400px]">
                    <div className="space-y-2">
                        {displayItems.map((item) => (
                            <ApprovalItemCard
                                key={item.id}
                                item={item}
                                onView={() => onViewItem?.(item.id)}
                                onApprove={onQuickApprove ? () => onQuickApprove(item.id) : undefined}
                                onReject={onQuickReject ? () => onQuickReject(item.id) : undefined}
                            />
                        ))}
                    </div>
                </ScrollArea>

                {(remainingCount > 0 || onViewAll) && (
                    <Button
                        variant="ghost"
                        size="sm"
                        className="w-full mt-3 text-xs text-slate-500"
                        onClick={onViewAll}
                    >
                        {remainingCount > 0 ? `Xem thêm ${remainingCount} mục` : 'Xem tất cả'}
                        <ChevronRight className="h-3.5 w-3.5 ml-1" />
                    </Button>
                )}
            </CardContent>
        </Card>
    );
}

// Mini version for sidebar
export function ApprovalQueueMini({
    items,
    onViewItem,
    onQuickApprove,
    onQuickReject,
    onViewAll,
}: {
    items: ApprovalItem[];
    onViewItem?: (id: number) => void;
    onQuickApprove?: (id: number) => void;
    onQuickReject?: (id: number) => void;
    onViewAll?: () => void;
}) {
    const displayItems = items.slice(0, 3);

    return (
        <div className="space-y-2">
            <div className="flex items-center justify-between px-1">
                <span className="text-xs font-medium text-slate-600">
                    <Clock className="inline h-3 w-3 mr-1" />
                    Chờ duyệt ({items.length})
                </span>
                {onViewAll && (
                    <Button variant="ghost" size="sm" className="h-6 text-[10px] px-2" onClick={onViewAll}>
                        Xem tất cả
                    </Button>
                )}
            </div>
            <div className="space-y-1.5">
                {displayItems.map((item) => (
                    <ApprovalItemCard
                        key={item.id}
                        item={item}
                        compact
                        onView={() => onViewItem?.(item.id)}
                        onApprove={onQuickApprove ? () => onQuickApprove(item.id) : undefined}
                        onReject={onQuickReject ? () => onQuickReject(item.id) : undefined}
                    />
                ))}
            </div>
        </div>
    );
}

export default ApprovalQueue;
