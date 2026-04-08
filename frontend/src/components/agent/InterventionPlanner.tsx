import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
    AlertTriangle, Users, TrendingDown, Clock,
    BookOpen, AlertCircle, ChevronRight, Sparkles,
    ArrowRight, Mail, MessageSquare, Target,
    UserX, GraduationCap, Shield
} from 'lucide-react';
import { useState, useMemo } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type InterventionUrgency = 'critical' | 'high' | 'medium' | 'low';
export type InterventionType = 'academic' | 'attendance' | 'engagement' | 'financial' | 'wellbeing';

export interface AtRiskStudent {
    studentId: number;
    studentCode: string;
    fullName: string;
    email?: string;
    riskScore: number; // 0–100 (higher = more at risk)
    urgency: InterventionUrgency;
    riskFactors: RiskFactor[];
    suggestedActions: SuggestedAction[];
    lastContactDate?: string;
}

export interface RiskFactor {
    type: InterventionType;
    label: string;
    details: string;
    severity: number; // 1-5
}

export interface SuggestedAction {
    id: string;
    title: string;
    description: string;
    type: 'email' | 'meeting' | 'referral' | 'notification' | 'grade_review';
    priority: 'immediate' | 'this_week' | 'this_month';
}

interface InterventionPlannerProps {
    students: AtRiskStudent[];
    sectionName?: string;
    onContact?: (studentId: number, method: string) => void;
    onTakeAction?: (studentId: number, actionId: string) => void;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const urgencyConfig: Record<InterventionUrgency, {
    label: string; color: string; bg: string; border: string;
}> = {
    critical: { label: 'Khẩn cấp', color: 'text-red-700', bg: 'bg-red-50', border: 'border-red-300' },
    high: { label: 'Cao', color: 'text-orange-700', bg: 'bg-orange-50', border: 'border-orange-300' },
    medium: { label: 'Trung bình', color: 'text-amber-700', bg: 'bg-amber-50', border: 'border-amber-300' },
    low: { label: 'Thấp', color: 'text-emerald-700', bg: 'bg-emerald-50', border: 'border-emerald-300' },
};

const riskTypeIcons: Record<InterventionType, typeof BookOpen> = {
    academic: BookOpen,
    attendance: UserX,
    engagement: Target,
    financial: AlertCircle,
    wellbeing: Shield,
};

const riskTypeLabels: Record<InterventionType, string> = {
    academic: 'Học thuật',
    attendance: 'Chuyên cần',
    engagement: 'Tương tác',
    financial: 'Tài chính',
    wellbeing: 'Sức khỏe',
};

const actionTypeIcons: Record<string, typeof Mail> = {
    email: Mail,
    meeting: Users,
    referral: ArrowRight,
    notification: MessageSquare,
    grade_review: GraduationCap,
};

// ─────────────────────────────────────────────
// Student Risk Card
// ─────────────────────────────────────────────
function StudentRiskCard({
    student,
    onContact,
    onTakeAction,
}: {
    student: AtRiskStudent;
    onContact?: (method: string) => void;
    onTakeAction?: (actionId: string) => void;
}) {
    const [expanded, setExpanded] = useState(false);
    const urgency = urgencyConfig[student.urgency];

    const riskColor = student.riskScore >= 80 ? '#ef4444' :
        student.riskScore >= 60 ? '#f59e0b' :
            student.riskScore >= 40 ? '#3b82f6' : '#10b981';

    return (
        <Card className={cn('border-2 transition-all', urgency.border, 'hover:shadow-md')}>
            <CardContent className="p-4">
                <div className="flex items-start gap-3">
                    {/* Risk score circle */}
                    <div className="relative h-12 w-12 shrink-0">
                        <svg className="h-12 w-12 -rotate-90" viewBox="0 0 48 48">
                            <circle cx="24" cy="24" r="20" fill="none" stroke="#e2e8f0" strokeWidth="4" />
                            <circle
                                cx="24" cy="24" r="20" fill="none"
                                stroke={riskColor}
                                strokeWidth="4"
                                strokeDasharray={`${student.riskScore * 1.257} 125.7`}
                                strokeLinecap="round"
                            />
                        </svg>
                        <div className="absolute inset-0 flex items-center justify-center">
                            <span className="text-[10px] font-bold" style={{ color: riskColor }}>{student.riskScore}</span>
                        </div>
                    </div>

                    <div className="flex-1 min-w-0">
                        {/* Header */}
                        <div className="flex items-center justify-between gap-2">
                            <div>
                                <h4 className="text-sm font-semibold text-slate-900">{student.fullName}</h4>
                                <code className="text-[10px] text-slate-400 font-mono">{student.studentCode}</code>
                            </div>
                            <Badge variant="outline" className={cn('text-[9px]', urgency.bg, urgency.color)}>
                                {urgency.label}
                            </Badge>
                        </div>

                        {/* Risk factors */}
                        <div className="flex flex-wrap gap-1, mt-2">
                            {student.riskFactors.map((factor, i) => {
                                const FactorIcon = riskTypeIcons[factor.type] || AlertCircle;
                                return (
                                    <Badge key={i} variant="outline" className="text-[9px] h-4 gap-1">
                                        <FactorIcon className="h-2.5 w-2.5" />
                                        {factor.label}
                                    </Badge>
                                );
                            })}
                        </div>

                        {/* Actions */}
                        <div className="mt-2">
                            <button
                                className="text-[10px] text-indigo-600 hover:text-indigo-700 font-medium flex items-center gap-1"
                                onClick={() => setExpanded(!expanded)}
                            >
                                <Sparkles className="h-3 w-3" />
                                {expanded ? 'Ẩn' : `${student.suggestedActions.length} Hành động đề xuất`}
                                <ChevronRight className={cn('h-3 w-3 transition-transform', expanded && 'rotate-90')} />
                            </button>

                            {expanded && (
                                <div className="mt-2 space-y-1.5">
                                    {student.suggestedActions.map((action) => {
                                        const ActionIcon = actionTypeIcons[action.type] || ArrowRight;
                                        return (
                                            <div
                                                key={action.id}
                                                className="flex items-start gap-2 p-2 rounded-md bg-slate-50 border"
                                            >
                                                <ActionIcon className="h-3.5 w-3.5 text-indigo-500 mt-0.5 shrink-0" />
                                                <div className="flex-1">
                                                    <p className="text-[11px] font-medium text-slate-800">{action.title}</p>
                                                    <p className="text-[10px] text-slate-500">{action.description}</p>
                                                </div>
                                                {onTakeAction && (
                                                    <Button
                                                        variant="outline"
                                                        size="sm"
                                                        className="h-5 text-[9px] px-2"
                                                        onClick={() => onTakeAction(action.id)}
                                                    >
                                                        Thực hiện
                                                    </Button>
                                                )}
                                            </div>
                                        );
                                    })}
                                </div>
                            )}
                        </div>

                        {/* Quick contact */}
                        <div className="flex items-center justify-between mt-2 pt-2 border-t">
                            <span className="text-[10px] text-slate-400">
                                {student.lastContactDate
                                    ? `Liên hệ gần nhất: ${new Date(student.lastContactDate).toLocaleDateString('vi-VN')}`
                                    : 'Chưa liên hệ'}
                            </span>
                            <div className="flex gap-1">
                                {onContact && (
                                    <>
                                        <Button variant="ghost" size="sm" className="h-6 text-[9px] px-2 gap-1" onClick={() => onContact('email')}>
                                            <Mail className="h-3 w-3" /> Email
                                        </Button>
                                        <Button variant="ghost" size="sm" className="h-6 text-[9px] px-2 gap-1" onClick={() => onContact('meeting')}>
                                            <Users className="h-3 w-3" /> Gặp mặt
                                        </Button>
                                    </>
                                )}
                            </div>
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
export function InterventionPlanner({
    students,
    sectionName,
    onContact,
    onTakeAction,
    className,
}: InterventionPlannerProps) {
    const [filter, setFilter] = useState<InterventionUrgency | 'all'>('all');

    const sorted = useMemo(() => {
        const filtered = filter === 'all' ? students : students.filter(s => s.urgency === filter);
        return filtered.sort((a, b) => b.riskScore - a.riskScore);
    }, [students, filter]);

    const counts = useMemo(() => ({
        critical: students.filter(s => s.urgency === 'critical').length,
        high: students.filter(s => s.urgency === 'high').length,
        medium: students.filter(s => s.urgency === 'medium').length,
        low: students.filter(s => s.urgency === 'low').length,
    }), [students]);

    const avgRiskScore = students.length > 0
        ? Math.round(students.reduce((s, st) => s + st.riskScore, 0) / students.length)
        : 0;

    return (
        <div className={cn('space-y-4', className)}>
            {/* Header */}
            <div>
                <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-red-500" />
                    Kế hoạch can thiệp
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                    {sectionName && `${sectionName} • `}{students.length} sinh viên cần chú ý
                </p>
            </div>

            {/* Summary */}
            <Card className="bg-gradient-to-br from-slate-50 to-red-50/20 border-red-100/50">
                <CardContent className="p-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-4">
                            <div className="relative h-14 w-14">
                                <svg className="h-14 w-14 -rotate-90" viewBox="0 0 56 56">
                                    <circle cx="28" cy="28" r="24" fill="none" stroke="#e2e8f0" strokeWidth="5" />
                                    <circle
                                        cx="28" cy="28" r="24" fill="none"
                                        stroke={avgRiskScore >= 60 ? '#ef4444' : avgRiskScore >= 40 ? '#f59e0b' : '#10b981'}
                                        strokeWidth="5"
                                        strokeDasharray={`${avgRiskScore * 1.508} 150.8`}
                                        strokeLinecap="round"
                                    />
                                </svg>
                                <div className="absolute inset-0 flex items-center justify-center">
                                    <span className="text-sm font-bold text-slate-700">{avgRiskScore}</span>
                                </div>
                            </div>
                            <div>
                                <p className="text-sm font-semibold text-slate-800">Điểm rủi ro TB</p>
                                <p className="text-xs text-slate-500">{students.length} SV theo dõi</p>
                            </div>
                        </div>
                        <div className="flex gap-3 text-center">
                            {counts.critical > 0 && (
                                <div>
                                    <p className="text-lg font-bold text-red-600">{counts.critical}</p>
                                    <p className="text-[10px] text-slate-400">Khẩn cấp</p>
                                </div>
                            )}
                            {counts.high > 0 && (
                                <div>
                                    <p className="text-lg font-bold text-orange-600">{counts.high}</p>
                                    <p className="text-[10px] text-slate-400">Cao</p>
                                </div>
                            )}
                            <div>
                                <p className="text-lg font-bold text-slate-600">{counts.medium + counts.low}</p>
                                <p className="text-[10px] text-slate-400">Khác</p>
                            </div>
                        </div>
                    </div>
                </CardContent>
            </Card>

            {/* Filter tabs */}
            <div className="flex gap-1.5 flex-wrap">
                {(['all', 'critical', 'high', 'medium', 'low'] as const).map(f => {
                    const count = f === 'all' ? students.length : counts[f];
                    const conf = f === 'all' ? null : urgencyConfig[f];
                    return (
                        <Button
                            key={f}
                            variant={filter === f ? 'default' : 'outline'}
                            size="sm"
                            className={cn('h-7 text-[10px] gap-1', filter !== f && conf?.color)}
                            onClick={() => setFilter(f)}
                        >
                            {f === 'all' ? 'Tất cả' : conf?.label} ({count})
                        </Button>
                    );
                })}
            </div>

            {/* Student list */}
            {sorted.length === 0 ? (
                <Card>
                    <CardContent className="py-8 text-center">
                        <Shield className="h-10 w-10 mx-auto mb-3 text-emerald-400" />
                        <p className="text-slate-600 font-medium">Không có SV nào cần can thiệp</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="space-y-3">
                    {sorted.map(student => (
                        <StudentRiskCard
                            key={student.studentId}
                            student={student}
                            onContact={onContact ? (method) => onContact(student.studentId, method) : undefined}
                            onTakeAction={onTakeAction ? (actionId) => onTakeAction(student.studentId, actionId) : undefined}
                        />
                    ))}
                </div>
            )}
        </div>
    );
}

export default InterventionPlanner;
