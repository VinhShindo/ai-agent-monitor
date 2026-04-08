import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';

import {
    AlertTriangle, Shield,
    BookOpen, AlertCircle, CheckCircle2, Activity,
    ArrowRight, Sparkles, BarChart3, Clock,
    ChevronRight, UserX, BookX, GraduationCap
} from 'lucide-react';
import { useState } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type RiskLevel = 'critical' | 'high' | 'medium' | 'low';
export type RiskCategory = 'academic' | 'attendance' | 'deadline' | 'prerequisite' | 'gpa' | 'progress';

export interface RiskAlert {
    id: string;
    title: string;
    description: string;
    category: RiskCategory;
    level: RiskLevel;
    affectedCourses?: string[];
    suggestedActions: string[];
    detectedAt: string;
    isAcknowledged?: boolean;
}

export interface RecoveryAction {
    id: string;
    title: string;
    description: string;
    priority: 'immediate' | 'short_term' | 'long_term';
    estimatedImpact: string;
    relatedRisks: string[];
}

interface RiskDetectionPanelProps {
    risks: RiskAlert[];
    recoveryActions?: RecoveryAction[];
    overallRiskScore?: number; // 0–100
    onAcknowledge?: (riskId: string) => void;
    onTakeAction?: (actionId: string) => void;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const levelConfig: Record<RiskLevel, {
    label: string; color: string; bgColor: string; borderColor: string;
    icon: typeof AlertTriangle; gradient: string;
}> = {
    critical: {
        label: 'Nghiêm trọng',
        color: 'text-red-700',
        bgColor: 'bg-red-50',
        borderColor: 'border-red-300',
        icon: AlertCircle,
        gradient: 'from-red-500 to-rose-600',
    },
    high: {
        label: 'Cao',
        color: 'text-orange-700',
        bgColor: 'bg-orange-50',
        borderColor: 'border-orange-300',
        icon: AlertTriangle,
        gradient: 'from-orange-500 to-amber-600',
    },
    medium: {
        label: 'Trung bình',
        color: 'text-amber-700',
        bgColor: 'bg-amber-50',
        borderColor: 'border-amber-300',
        icon: Activity,
        gradient: 'from-amber-500 to-yellow-600',
    },
    low: {
        label: 'Thấp',
        color: 'text-emerald-700',
        bgColor: 'bg-emerald-50',
        borderColor: 'border-emerald-300',
        icon: CheckCircle2,
        gradient: 'from-emerald-500 to-green-600',
    },
};

const categoryConfig: Record<RiskCategory, { label: string; icon: typeof BookOpen; color: string }> = {
    academic: { label: 'Học thuật', icon: BookOpen, color: 'text-blue-500' },
    attendance: { label: 'Chuyên cần', icon: UserX, color: 'text-orange-500' },
    deadline: { label: 'Deadline', icon: Clock, color: 'text-red-500' },
    prerequisite: { label: 'Tiên quyết', icon: BookX, color: 'text-violet-500' },
    gpa: { label: 'GPA', icon: BarChart3, color: 'text-indigo-500' },
    progress: { label: 'Tiến độ', icon: GraduationCap, color: 'text-teal-500' },
};

const priorityConfig: Record<string, { label: string; color: string; bg: string }> = {
    immediate: { label: 'Khẩn cấp', color: 'text-red-700', bg: 'bg-red-50' },
    short_term: { label: 'Ngắn hạn', color: 'text-amber-700', bg: 'bg-amber-50' },
    long_term: { label: 'Dài hạn', color: 'text-blue-700', bg: 'bg-blue-50' },
};

// ─────────────────────────────────────────────
// Risk Alert Card
// ─────────────────────────────────────────────
function RiskAlertCard({
    risk,
    onAcknowledge,
}: {
    risk: RiskAlert;
    onAcknowledge?: () => void;
}) {
    const [expanded, setExpanded] = useState(false);
    const level = levelConfig[risk.level];
    const category = categoryConfig[risk.category];
    const LevelIcon = level.icon;
    const CategoryIcon = category.icon;

    return (
        <Card className={cn(
            'border-2 transition-all duration-200',
            level.borderColor,
            risk.isAcknowledged && 'opacity-50',
            !risk.isAcknowledged && 'hover:shadow-md'
        )}>
            <CardContent className="p-4">
                <div className="flex items-start gap-3">
                    {/* Severity indicator */}
                    <div className={cn(
                        'h-10 w-10 rounded-lg flex items-center justify-center shrink-0',
                        level.bgColor
                    )}>
                        <LevelIcon className={cn('h-5 w-5', level.color)} />
                    </div>

                    <div className="flex-1 min-w-0">
                        {/* Title row */}
                        <div className="flex items-center justify-between gap-2">
                            <h4 className="text-sm font-semibold text-slate-900 truncate">
                                {risk.title}
                            </h4>
                            <div className="flex items-center gap-1.5 shrink-0">
                                <Badge variant="outline" className={cn('text-[10px]', level.bgColor, level.color)}>
                                    {level.label}
                                </Badge>
                                <Badge variant="outline" className="text-[10px]">
                                    <CategoryIcon className={cn('h-2.5 w-2.5 mr-1', category.color)} />
                                    {category.label}
                                </Badge>
                            </div>
                        </div>

                        {/* Description */}
                        <p className="text-xs text-slate-500 mt-1">{risk.description}</p>

                        {/* Affected courses */}
                        {risk.affectedCourses && risk.affectedCourses.length > 0 && (
                            <div className="flex gap-1.5 mt-2 flex-wrap">
                                {risk.affectedCourses.map((c) => (
                                    <code key={c} className="text-[10px] px-1.5 py-0.5 bg-slate-100 rounded text-slate-600 font-mono">
                                        {c}
                                    </code>
                                ))}
                            </div>
                        )}

                        {/* Expand for suggestions */}
                        {risk.suggestedActions.length > 0 && (
                            <div className="mt-2">
                                <button
                                    className="text-[10px] text-indigo-600 hover:text-indigo-700 font-medium flex items-center gap-1"
                                    onClick={() => setExpanded(!expanded)}
                                >
                                    <Sparkles className="h-3 w-3" />
                                    {expanded ? 'Ẩn gợi ý' : `${risk.suggestedActions.length} Gợi ý khắc phục`}
                                    <ChevronRight className={cn('h-3 w-3 transition-transform', expanded && 'rotate-90')} />
                                </button>
                                {expanded && (
                                    <div className="mt-2 space-y-1.5 ml-4">
                                        {risk.suggestedActions.map((action, i) => (
                                            <div key={i} className="flex items-start gap-2 text-xs text-slate-600">
                                                <ArrowRight className="h-3 w-3 text-indigo-400 mt-0.5 shrink-0" />
                                                <span>{action}</span>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Actions */}
                        <div className="flex items-center justify-between mt-3">
                            <span className="text-[10px] text-slate-400">
                                {new Date(risk.detectedAt).toLocaleDateString('vi-VN')}
                            </span>
                            {!risk.isAcknowledged && onAcknowledge && (
                                <Button variant="outline" size="sm" className="h-6 text-[10px]" onClick={onAcknowledge}>
                                    <CheckCircle2 className="h-3 w-3 mr-1" /> Đã xem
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
export function RiskDetectionPanel({
    risks,
    recoveryActions = [],
    overallRiskScore = 0,
    onAcknowledge,
    onTakeAction,
    className,
}: RiskDetectionPanelProps) {
    const [showAcknowledged, setShowAcknowledged] = useState(false);

    const activeRisks = risks.filter(r => !r.isAcknowledged);
    const acknowledgedRisks = risks.filter(r => r.isAcknowledged);
    const criticalCount = activeRisks.filter(r => r.level === 'critical').length;
    const highCount = activeRisks.filter(r => r.level === 'high').length;

    const scoreColor = overallRiskScore >= 70 ? 'text-emerald-600' :
        overallRiskScore >= 40 ? 'text-amber-600' : 'text-red-600';
    const scoreLabel = overallRiskScore >= 70 ? 'Tốt' :
        overallRiskScore >= 40 ? 'Cần chú ý' : 'Cảnh báo';

    return (
        <div className={cn('space-y-5', className)}>
            {/* Header */}
            <div className="flex items-start justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <Shield className="h-4 w-4 text-indigo-500" />
                        Phát hiện rủi ro & Khôi phục
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                        {activeRisks.length} rủi ro đang hoạt động
                        {criticalCount > 0 && ` • ${criticalCount} nghiêm trọng`}
                    </p>
                </div>
            </div>

            {/* Risk Score */}
            <Card className="bg-gradient-to-br from-slate-50 to-indigo-50/30 border-indigo-100">
                <CardContent className="p-4">
                    <div className="flex items-center gap-4">
                        <div className="relative h-16 w-16">
                            <svg className="h-16 w-16 -rotate-90" viewBox="0 0 64 64">
                                <circle cx="32" cy="32" r="28" fill="none" stroke="#e2e8f0" strokeWidth="6" />
                                <circle
                                    cx="32" cy="32" r="28" fill="none"
                                    stroke={overallRiskScore >= 70 ? '#10b981' : overallRiskScore >= 40 ? '#f59e0b' : '#ef4444'}
                                    strokeWidth="6"
                                    strokeDasharray={`${overallRiskScore * 1.759} 175.9`}
                                    strokeLinecap="round"
                                />
                            </svg>
                            <div className="absolute inset-0 flex items-center justify-center">
                                <span className={cn('text-sm font-bold', scoreColor)}>{overallRiskScore}</span>
                            </div>
                        </div>
                        <div>
                            <p className={cn('text-sm font-semibold', scoreColor)}>{scoreLabel}</p>
                            <p className="text-xs text-slate-500">Điểm sức khỏe học tập</p>
                        </div>
                        <div className="ml-auto flex gap-4 text-center">
                            {criticalCount > 0 && (
                                <div>
                                    <p className="text-lg font-bold text-red-600">{criticalCount}</p>
                                    <p className="text-[10px] text-slate-400">Nghiêm trọng</p>
                                </div>
                            )}
                            {highCount > 0 && (
                                <div>
                                    <p className="text-lg font-bold text-orange-600">{highCount}</p>
                                    <p className="text-[10px] text-slate-400">Cao</p>
                                </div>
                            )}
                            <div>
                                <p className="text-lg font-bold text-slate-600">{activeRisks.length}</p>
                                <p className="text-[10px] text-slate-400">Tổng rủi ro</p>
                            </div>
                        </div>
                    </div>
                </CardContent>
            </Card>

            {/* Active Risks */}
            {activeRisks.length === 0 ? (
                <Card>
                    <CardContent className="py-8 text-center">
                        <CheckCircle2 className="h-10 w-10 mx-auto mb-3 text-emerald-400" />
                        <p className="text-slate-600 font-medium">Không có rủi ro nào</p>
                        <p className="text-xs text-slate-400 mt-1">Tình trạng học tập đang rất tốt!</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="space-y-3">
                    {activeRisks
                        .sort((a, b) => {
                            const order: Record<RiskLevel, number> = { critical: 0, high: 1, medium: 2, low: 3 };
                            return order[a.level] - order[b.level];
                        })
                        .map((risk) => (
                            <RiskAlertCard
                                key={risk.id}
                                risk={risk}
                                onAcknowledge={() => onAcknowledge?.(risk.id)}
                            />
                        ))
                    }
                </div>
            )}

            {/* Recovery Actions */}
            {recoveryActions.length > 0 && (
                <Card>
                    <CardHeader className="pb-2">
                        <CardTitle className="text-sm flex items-center gap-2">
                            <Sparkles className="h-4 w-4 text-violet-500" />
                            Kế hoạch khôi phục AI
                        </CardTitle>
                        <CardDescription className="text-xs">
                            Các hành động được đề xuất dựa trên phân tích rủi ro
                        </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-2">
                        {recoveryActions.map((action) => {
                            const priority = priorityConfig[action.priority] || priorityConfig.short_term;
                            return (
                                <div
                                    key={action.id}
                                    className="flex items-start gap-3 p-3 rounded-lg border bg-white hover:bg-slate-50/50 transition-colors"
                                >
                                    <div className={cn('mt-0.5', priority.color)}>
                                        <ArrowRight className="h-4 w-4" />
                                    </div>
                                    <div className="flex-1">
                                        <div className="flex items-center gap-2">
                                            <h5 className="text-xs font-semibold text-slate-900">{action.title}</h5>
                                            <Badge variant="outline" className={cn('text-[9px]', priority.bg, priority.color)}>
                                                {priority.label}
                                            </Badge>
                                        </div>
                                        <p className="text-[10px] text-slate-500 mt-0.5">{action.description}</p>
                                        <p className="text-[10px] text-indigo-600 mt-1">
                                            Dự kiến: {action.estimatedImpact}
                                        </p>
                                    </div>
                                    {onTakeAction && (
                                        <Button
                                            variant="outline"
                                            size="sm"
                                            className="h-7 text-[10px] shrink-0"
                                            onClick={() => onTakeAction(action.id)}
                                        >
                                            Thực hiện
                                        </Button>
                                    )}
                                </div>
                            );
                        })}
                    </CardContent>
                </Card>
            )}

            {/* Acknowledged risks toggle */}
            {acknowledgedRisks.length > 0 && (
                <div>
                    <button
                        className="text-xs text-slate-400 hover:text-slate-600 flex items-center gap-1"
                        onClick={() => setShowAcknowledged(!showAcknowledged)}
                    >
                        <ChevronRight className={cn('h-3 w-3 transition-transform', showAcknowledged && 'rotate-90')} />
                        {acknowledgedRisks.length} rủi ro đã xem xét
                    </button>
                    {showAcknowledged && (
                        <div className="space-y-2 mt-2">
                            {acknowledgedRisks.map((risk) => (
                                <RiskAlertCard key={risk.id} risk={risk} />
                            ))}
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

export default RiskDetectionPanel;
