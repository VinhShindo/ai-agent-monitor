import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
    AlertTriangle, TrendingDown, Users,
    ChevronRight, Sparkles, Eye,
    Shield, BarChart3, Target,
    ArrowUp, ArrowDown, Minus
} from 'lucide-react';
import { useState, useMemo } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type WarningLevel = 'critical' | 'warning' | 'watch' | 'normal';
export type TrendDirection = 'improving' | 'stable' | 'declining';

export interface StudentWarning {
    studentId: number;
    studentCode: string;
    fullName: string;
    classCode?: string;
    gpa10: number | null;
    creditsEarned: number;
    warningLevel: WarningLevel;
    riskReasons: string[];
    trend: TrendDirection;
    aiRecommendation?: string;
}

export interface ClassSummary {
    classCode: string;
    className: string;
    totalStudents: number;
    atRisk: number;
    avgGpa: number;
    warningBreakdown: Record<WarningLevel, number>;
}

interface EarlyWarningDashboardProps {
    students: StudentWarning[];
    classSummaries: ClassSummary[];
    className?: string;
    onViewStudent?: (studentId: number) => void;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const warningConfig: Record<WarningLevel, { label: string; color: string; bg: string; ring: string }> = {
    critical: { label: 'Nguy hiểm', color: 'text-red-700', bg: 'bg-red-50', ring: 'ring-red-300' },
    warning: { label: 'Cảnh báo', color: 'text-amber-700', bg: 'bg-amber-50', ring: 'ring-amber-300' },
    watch: { label: 'Theo dõi', color: 'text-blue-700', bg: 'bg-blue-50', ring: 'ring-blue-300' },
    normal: { label: 'Bình thường', color: 'text-emerald-700', bg: 'bg-emerald-50', ring: 'ring-emerald-300' },
};

const trendIcons = {
    improving: ArrowUp,
    stable: Minus,
    declining: ArrowDown,
};

const trendColors = {
    improving: 'text-emerald-500',
    stable: 'text-slate-400',
    declining: 'text-red-500',
};

// ─────────────────────────────────────────────
// Heatmap Cell
// ─────────────────────────────────────────────
function ClassHeatmapCard({ cls }: { cls: ClassSummary }) {
    const riskPercent = cls.totalStudents > 0 ? (cls.atRisk / cls.totalStudents) * 100 : 0;
    const hue = riskPercent < 10 ? 142 : riskPercent < 25 ? 45 : riskPercent < 50 ? 20 : 0;
    const saturation = Math.min(100, riskPercent * 2);

    return (
        <Card className="hover:shadow-sm transition-shadow cursor-pointer">
            <CardContent className="p-3">
                <div className="flex items-center justify-between mb-2">
                    <h5 className="text-xs font-semibold text-slate-900">{cls.classCode}</h5>
                    <div
                        className="h-3 w-3 rounded-full"
                        style={{ backgroundColor: `hsl(${hue}, ${saturation}%, 50%)` }}
                        title={`${riskPercent.toFixed(0)}% at risk`}
                    />
                </div>
                <div className="grid grid-cols-2 gap-1 text-[10px] text-slate-500">
                    <span>SV: {cls.totalStudents}</span>
                    <span className="text-right text-red-600">{cls.atRisk} rủi ro</span>
                    <span>GPA TB: {cls.avgGpa.toFixed(1)}</span>
                    <span className="text-right">{riskPercent.toFixed(0)}%</span>
                </div>
                {/* Mini breakdown bar */}
                <div className="flex h-1.5 rounded-full overflow-hidden mt-2">
                    {cls.warningBreakdown.critical > 0 && (
                        <div className="bg-red-500" style={{ width: `${(cls.warningBreakdown.critical / cls.totalStudents) * 100}%` }} />
                    )}
                    {cls.warningBreakdown.warning > 0 && (
                        <div className="bg-amber-500" style={{ width: `${(cls.warningBreakdown.warning / cls.totalStudents) * 100}%` }} />
                    )}
                    {cls.warningBreakdown.watch > 0 && (
                        <div className="bg-blue-400" style={{ width: `${(cls.warningBreakdown.watch / cls.totalStudents) * 100}%` }} />
                    )}
                    {cls.warningBreakdown.normal > 0 && (
                        <div className="bg-emerald-400" style={{ width: `${(cls.warningBreakdown.normal / cls.totalStudents) * 100}%` }} />
                    )}
                </div>
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────
// Warning Student Row
// ─────────────────────────────────────────────
function StudentWarningRow({
    student,
    onView,
}: {
    student: StudentWarning;
    onView?: () => void;
}) {
    const [expanded, setExpanded] = useState(false);
    const w = warningConfig[student.warningLevel];
    const TrendIcon = trendIcons[student.trend];

    return (
        <div className={cn('p-3 rounded-lg border', w.bg)}>
            <div className="flex items-center gap-3">
                <div className={cn('h-2.5 w-2.5 rounded-full shrink-0',
                    student.warningLevel === 'critical' ? 'bg-red-500 animate-pulse' :
                        student.warningLevel === 'warning' ? 'bg-amber-500' :
                            student.warningLevel === 'watch' ? 'bg-blue-500' : 'bg-emerald-500'
                )} />
                <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-slate-900">{student.fullName}</span>
                        <code className="text-[9px] text-slate-400 font-mono">{student.studentCode}</code>
                        <Badge variant="outline" className={cn('text-[8px] h-3.5 px-1', w.color)}>{w.label}</Badge>
                        <TrendIcon className={cn('h-3 w-3 ml-auto', trendColors[student.trend])} />
                    </div>
                    <div className="flex items-center gap-3 mt-0.5 text-[10px] text-slate-500">
                        <span>GPA: <strong>{student.gpa10?.toFixed(1) ?? 'N/A'}</strong></span>
                        <span>TC: <strong>{student.creditsEarned}</strong></span>
                        {student.classCode && <span>Lớp: {student.classCode}</span>}
                    </div>
                </div>
                <div className="flex gap-1">
                    <Button variant="ghost" size="sm" className="h-6 text-[9px] px-2" onClick={() => setExpanded(!expanded)}>
                        <ChevronRight className={cn('h-3 w-3 transition-transform', expanded && 'rotate-90')} />
                    </Button>
                    {onView && (
                        <Button variant="ghost" size="sm" className="h-6 text-[9px] px-2" onClick={onView}>
                            <Eye className="h-3 w-3" />
                        </Button>
                    )}
                </div>
            </div>
            {expanded && (
                <div className="mt-2 pl-5.5 space-y-1.5">
                    <div className="flex flex-wrap gap-1">
                        {student.riskReasons.map((r, i) => (
                            <Badge key={i} variant="outline" className="text-[9px]">{r}</Badge>
                        ))}
                    </div>
                    {student.aiRecommendation && (
                        <div className="flex items-start gap-1.5 p-2 rounded-md bg-indigo-50 border border-indigo-100">
                            <Sparkles className="h-3 w-3 text-indigo-500 mt-0.5 shrink-0" />
                            <p className="text-[10px] text-slate-600">{student.aiRecommendation}</p>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function EarlyWarningDashboard({
    students,
    classSummaries,
    className,
    onViewStudent,
}: EarlyWarningDashboardProps) {
    const [filterLevel, setFilterLevel] = useState<WarningLevel | 'all'>('all');

    const counts = useMemo(() => ({
        critical: students.filter(s => s.warningLevel === 'critical').length,
        warning: students.filter(s => s.warningLevel === 'warning').length,
        watch: students.filter(s => s.warningLevel === 'watch').length,
        normal: students.filter(s => s.warningLevel === 'normal').length,
    }), [students]);

    const filtered = useMemo(() => {
        const result = filterLevel === 'all' ? students : students.filter(s => s.warningLevel === filterLevel);
        const order: Record<string, number> = { critical: 0, warning: 1, watch: 2, normal: 3 };
        return result.sort((a, b) => (order[a.warningLevel] ?? 3) - (order[b.warningLevel] ?? 3));
    }, [students, filterLevel]);

    return (
        <div className={cn('space-y-5', className)}>
            {/* Header */}
            <div>
                <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                    <Shield className="h-4 w-4 text-red-500" />
                    Cảnh báo sớm
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">{students.length} sinh viên đang theo dõi</p>
            </div>

            {/* Overview Gauges */}
            <div className="grid grid-cols-4 gap-2">
                {(Object.keys(warningConfig) as WarningLevel[]).map(level => {
                    const conf = warningConfig[level];
                    return (
                        <Card
                            key={level}
                            className={cn(
                                'cursor-pointer hover:shadow-sm transition-shadow',
                                filterLevel === level && `ring-2 ${conf.ring}`,
                                conf.bg
                            )}
                            onClick={() => setFilterLevel(filterLevel === level ? 'all' : level)}
                        >
                            <CardContent className="p-3 text-center">
                                <p className={cn('text-lg font-bold', conf.color)}>{counts[level]}</p>
                                <p className="text-[10px] text-slate-500">{conf.label}</p>
                            </CardContent>
                        </Card>
                    );
                })}
            </div>

            {/* Class heatmap */}
            {classSummaries.length > 0 && (
                <div>
                    <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                        <BarChart3 className="h-3.5 w-3.5 text-blue-500" />
                        Bản đồ nhiệt theo lớp
                    </h4>
                    <div className="grid grid-cols-3 gap-2">
                        {classSummaries.map(cls => (
                            <ClassHeatmapCard key={cls.classCode} cls={cls} />
                        ))}
                    </div>
                </div>
            )}

            {/* Students list */}
            <div>
                <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                    <AlertTriangle className="h-3.5 w-3.5 text-red-500" />
                    Sinh viên ({filtered.length})
                </h4>
                {filtered.length === 0 ? (
                    <Card>
                        <CardContent className="py-6 text-center">
                            <Shield className="h-8 w-8 mx-auto mb-2 text-emerald-400" />
                            <p className="text-sm text-slate-600">Không có SV nào ở mức cảnh báo này</p>
                        </CardContent>
                    </Card>
                ) : (
                    <div className="space-y-2">
                        {filtered.map(student => (
                            <StudentWarningRow
                                key={student.studentId}
                                student={student}
                                onView={onViewStudent ? () => onViewStudent(student.studentId) : undefined}
                            />
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}

export default EarlyWarningDashboard;
