import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import {
    Eye, Check, X, Clock, Undo2, FileText, AlertTriangle,
    Users, Calendar, ChevronDown, ChevronUp, Sparkles, Circle, BookOpen,
    Trash2, ListChecks, Bell, Megaphone, FileQuestion, Ruler, BarChart3,
    MessageSquareWarning, MessageCircle, Siren, ShieldPlus, Mail, AtSign,
    CheckSquare, Zap
} from 'lucide-react';
import { useState } from 'react';

export type ActionStatus = 'pending' | 'approved' | 'rejected' | 'scheduled' | 'executing' | 'executed' | 'failed' | 'cancelled' | 'undone';
export type RiskLevel = 'low' | 'medium' | 'high' | 'critical';

export interface AgentAction {
    id: number;
    actionType: string;
    title: string;
    description: string;
    impact: {
        summary: string;
        affectedEntities: string[];
        affectedCount?: number;
    };
    riskLevel: RiskLevel;
    risks?: string[];
    alternatives?: { title: string; description: string }[];
    status: ActionStatus;
    requiresApproval: boolean;
    canUndo: boolean;
    scheduledFor?: string;
    createdAt: string;
    executedAt?: string;
    createdByAgent?: string;
    previewData?: any;
}

interface ActionCardProps {
    action: AgentAction;
    onPreview?: () => void;
    onApprove?: () => void;
    onReject?: (reason?: string) => void;
    onExecute?: () => void;
    onSchedule?: (time: Date) => void;
    onUndo?: () => void;
    onViewChanges?: () => void;
    showDetails?: boolean;
    compact?: boolean;
    className?: string;
}

const riskConfig: Record<RiskLevel, { color: string; bgColor: string; borderColor: string; icon: typeof Circle; label: string }> = {
    low: {
        color: 'text-emerald-600',
        bgColor: 'bg-emerald-50',
        borderColor: 'border-emerald-200',
        icon: Circle,
        label: 'Rủi ro thấp',
    },
    medium: {
        color: 'text-amber-600',
        bgColor: 'bg-amber-50',
        borderColor: 'border-amber-200',
        icon: Circle,
        label: 'Rủi ro trung bình',
    },
    high: {
        color: 'text-orange-600',
        bgColor: 'bg-orange-50',
        borderColor: 'border-orange-200',
        icon: Circle,
        label: 'Rủi ro cao',
    },
    critical: {
        color: 'text-red-600',
        bgColor: 'bg-red-50',
        borderColor: 'border-red-200',
        icon: Circle,
        label: 'Rủi ro nghiêm trọng',
    },
};

const statusConfig: Record<ActionStatus, { color: string; bgColor: string; label: string }> = {
    pending: { color: 'text-slate-600', bgColor: 'bg-slate-100', label: 'Chờ duyệt' },
    approved: { color: 'text-blue-600', bgColor: 'bg-blue-100', label: 'Đã duyệt' },
    rejected: { color: 'text-red-600', bgColor: 'bg-red-100', label: 'Từ chối' },
    scheduled: { color: 'text-purple-600', bgColor: 'bg-purple-100', label: 'Đã lên lịch' },
    executing: { color: 'text-blue-600', bgColor: 'bg-blue-100', label: 'Đang thực thi' },
    executed: { color: 'text-emerald-600', bgColor: 'bg-emerald-100', label: 'Đã thực hiện' },
    failed: { color: 'text-red-600', bgColor: 'bg-red-100', label: 'Thất bại' },
    cancelled: { color: 'text-slate-500', bgColor: 'bg-slate-100', label: 'Đã hủy' },
    undone: { color: 'text-amber-600', bgColor: 'bg-amber-100', label: 'Đã hoàn tác' },
};

const actionTypeIcons: Record<string, typeof Sparkles> = {
    register_course: BookOpen,
    drop_course: Trash2,
    create_study_plan: ListChecks,
    send_reminder: Bell,
    schedule_meeting: Calendar,
    create_announcement: Megaphone,
    create_assignment: FileText,
    create_quiz: FileQuestion,
    create_rubric: Ruler,
    suggest_grade: BarChart3,
    send_warning: MessageSquareWarning,
    send_feedback: MessageCircle,
    flag_at_risk: Siren,
    create_intervention: ShieldPlus,
    send_message: Mail,
    send_email: AtSign,
    create_task: CheckSquare,
    custom: Zap,
};

export function ActionCard({
    action,
    onPreview,
    onApprove,
    onReject,
    onExecute,
    onSchedule,
    onUndo,
    onViewChanges,
    showDetails = false,
    compact = false,
    className,
}: ActionCardProps) {
    const [isExpanded, setIsExpanded] = useState(showDetails);
    const [showAlternatives, setShowAlternatives] = useState(false);

    const riskCfg = riskConfig[action.riskLevel];
    const statusCfg = statusConfig[action.status];
    const ActionIcon = actionTypeIcons[action.actionType] || actionTypeIcons.custom;
    const RiskIcon = riskCfg.icon;

    const isPending = action.status === 'pending';
    const isExecuted = action.status === 'executed';
    const canTakeAction = isPending && action.requiresApproval;

    if (compact) {
        return (
            <div
                className={cn(
                    'flex items-center gap-3 p-3 rounded-xl border transition-all cursor-pointer hover:shadow-sm',
                    riskCfg.borderColor,
                    riskCfg.bgColor,
                    className
                )}
                onClick={() => onPreview?.()}
            >
                <div className={cn('p-2 rounded-lg', riskCfg.bgColor)}>
                    <ActionIcon className={cn('h-4 w-4', riskCfg.color)} />
                </div>
                <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-800 truncate">{action.title}</p>
                    <p className="text-xs text-slate-500">{action.impact.summary}</p>
                </div>
                <Badge variant="outline" className={cn('text-[10px]', riskCfg.color, riskCfg.bgColor)}>
                    {riskCfg.label}
                </Badge>
                {canTakeAction && (
                    <div className="flex gap-1">
                        <Button size="sm" variant="ghost" className="h-7 w-7 p-0 text-emerald-600" onClick={(e) => { e.stopPropagation(); onApprove?.(); }}>
                            <Check className="h-4 w-4" />
                        </Button>
                        <Button size="sm" variant="ghost" className="h-7 w-7 p-0 text-red-600" onClick={(e) => { e.stopPropagation(); onReject?.(); }}>
                            <X className="h-4 w-4" />
                        </Button>
                    </div>
                )}
            </div>
        );
    }

    return (
        <Card className={cn('overflow-hidden transition-all', riskCfg.borderColor, className)}>
            <CardHeader className={cn('p-4 pb-3', riskCfg.bgColor)}>
                <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3">
                        <div className={cn('p-2 rounded-lg', riskCfg.bgColor)}>
                            <ActionIcon className={cn('h-5 w-5', riskCfg.color)} />
                        </div>
                        <div>
                            <h3 className="text-sm font-semibold text-slate-900">{action.title}</h3>
                            <p className="text-xs text-slate-600 mt-0.5">{action.description}</p>
                            {action.createdByAgent && (
                                <p className="text-[10px] text-slate-400 mt-1">
                                    <Sparkles className="inline h-3 w-3 mr-1" />
                                    Tạo bởi: {action.createdByAgent}
                                </p>
                            )}
                        </div>
                    </div>
                    <Badge variant="outline" className={cn('text-[10px] shrink-0', statusCfg.bgColor, statusCfg.color)}>
                        {statusCfg.label}
                    </Badge>
                </div>
            </CardHeader>

            <CardContent className="p-4 space-y-3">
                {/* Impact section */}
                <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                    <div className="flex items-center gap-2 mb-2">
                        <Users className="h-4 w-4 text-slate-400" />
                        <span className="text-xs font-medium text-slate-700">Tác động</span>
                    </div>
                    <p className="text-sm text-slate-600">{action.impact.summary}</p>
                    {action.impact.affectedCount && action.impact.affectedCount > 0 && (
                        <Badge variant="outline" className="mt-2 text-[10px]">
                            {action.impact.affectedCount} đối tượng bị ảnh hưởng
                        </Badge>
                    )}
                </div>

                {/* Risk section */}
                <div className={cn('p-3 rounded-lg border', riskCfg.bgColor, riskCfg.borderColor)}>
                    <div className="flex items-center gap-2">
                        <RiskIcon
                            className={cn(
                                'h-3.5 w-3.5 fill-current',
                                riskCfg.color,
                                action.riskLevel === 'critical' && 'fill-current',
                                action.riskLevel === 'high' && 'fill-current',
                                action.riskLevel === 'medium' && 'fill-current',
                                action.riskLevel === 'low' && 'fill-current'
                            )}
                        />
                        <span className={cn('text-xs font-medium', riskCfg.color)}>{riskCfg.label}</span>
                    </div>
                    {action.risks && action.risks.length > 0 && (
                        <ul className="mt-2 space-y-1">
                            {action.risks.map((risk, i) => (
                                <li key={i} className="text-xs text-slate-600 flex items-start gap-2">
                                    <AlertTriangle className="h-3 w-3 text-amber-500 mt-0.5 shrink-0" />
                                    {risk}
                                </li>
                            ))}
                        </ul>
                    )}
                </div>

                {/* Expandable details */}
                {action.alternatives && action.alternatives.length > 0 && (
                    <div>
                        <Button
                            variant="ghost"
                            size="sm"
                            className="w-full text-xs text-slate-500"
                            onClick={() => setShowAlternatives(!showAlternatives)}
                        >
                            {showAlternatives ? <ChevronUp className="h-3.5 w-3.5 mr-1" /> : <ChevronDown className="h-3.5 w-3.5 mr-1" />}
                            {showAlternatives ? 'Ẩn' : 'Xem'} {action.alternatives.length} phương án thay thế
                        </Button>
                        {showAlternatives && (
                            <div className="mt-2 space-y-2">
                                {action.alternatives.map((alt, i) => (
                                    <div key={i} className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                                        <p className="text-xs font-medium text-slate-700">{alt.title}</p>
                                        <p className="text-[11px] text-slate-500">{alt.description}</p>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {/* Scheduled time */}
                {action.scheduledFor && (
                    <div className="flex items-center gap-2 text-xs text-purple-600">
                        <Calendar className="h-3.5 w-3.5" />
                        Lên lịch: {new Date(action.scheduledFor).toLocaleString('vi-VN')}
                    </div>
                )}
            </CardContent>

            <Separator />

            <CardFooter className="p-3 flex flex-wrap gap-2">
                {/* Preview button */}
                {onPreview && (
                    <Button variant="outline" size="sm" className="text-xs" onClick={onPreview}>
                        <Eye className="h-3.5 w-3.5 mr-1" />
                        Xem trước
                    </Button>
                )}

                {/* Approval buttons */}
                {canTakeAction && (
                    <>
                        {onApprove && (
                            <Button size="sm" className="text-xs bg-emerald-600 hover:bg-emerald-700" onClick={onApprove}>
                                <Check className="h-3.5 w-3.5 mr-1" />
                                Duyệt
                            </Button>
                        )}
                        {onReject && (
                            <Button variant="outline" size="sm" className="text-xs text-red-600 border-red-200 hover:bg-red-50" onClick={() => onReject()}>
                                <X className="h-3.5 w-3.5 mr-1" />
                                Từ chối
                            </Button>
                        )}
                    </>
                )}

                {/* Execute button for approved actions */}
                {action.status === 'approved' && onExecute && (
                    <Button size="sm" className="text-xs" onClick={onExecute}>
                        Thực hiện ngay
                    </Button>
                )}

                {/* Schedule button */}
                {isPending && onSchedule && (
                    <Button variant="outline" size="sm" className="text-xs" onClick={() => onSchedule(new Date())}>
                        <Clock className="h-3.5 w-3.5 mr-1" />
                        Lên lịch
                    </Button>
                )}

                {/* View changes for executed */}
                {isExecuted && onViewChanges && (
                    <Button variant="outline" size="sm" className="text-xs" onClick={onViewChanges}>
                        <FileText className="h-3.5 w-3.5 mr-1" />
                        Xem thay đổi
                    </Button>
                )}

                {/* Undo button */}
                {isExecuted && action.canUndo && onUndo && (
                    <Button variant="outline" size="sm" className="text-xs text-amber-600 border-amber-200 hover:bg-amber-50" onClick={onUndo}>
                        <Undo2 className="h-3.5 w-3.5 mr-1" />
                        Hoàn tác
                    </Button>
                )}
            </CardFooter>
        </Card>
    );
}

// Mini version for queue display
export function ActionCardMini({ action, onClick }: { action: AgentAction; onClick?: () => void }) {
    const riskCfg = riskConfig[action.riskLevel];
    const ActionIcon = actionTypeIcons[action.actionType] || actionTypeIcons.custom;
    const RiskIcon = riskCfg.icon;

    return (
        <div
            className={cn(
                'flex items-center gap-2 p-2 rounded-lg border cursor-pointer transition-all hover:shadow-sm',
                riskCfg.borderColor,
                riskCfg.bgColor
            )}
            onClick={onClick}
        >
            <RiskIcon className={cn('h-3 w-3 fill-current', riskCfg.color)} />
            <ActionIcon className={cn('h-4 w-4', riskCfg.color)} />
            <span className="text-xs font-medium text-slate-700 truncate flex-1">{action.title}</span>
            <Badge variant="outline" className="text-[9px]">
                {action.impact.affectedCount || '1'}
            </Badge>
        </div>
    );
}

export default ActionCard;
