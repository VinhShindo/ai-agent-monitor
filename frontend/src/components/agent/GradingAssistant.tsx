import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import {
    BarChart3, TrendingUp, TrendingDown, AlertTriangle,
    CheckCircle2, Users, Award, Sparkles,
    ChevronRight, ArrowRight, Eye, Lightbulb,
    PieChart
} from 'lucide-react';
import { useState, useMemo } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export interface StudentGradeRow {
    enrollmentId: number;
    studentCode: string;
    fullName: string;
    attendanceScore: number | null;
    midterm1Score: number | null;
    midterm2Score: number | null;
    finalScore: number | null;
    totalScore: number | null;
    letterGrade: string | null;
}

export interface GradeInsight {
    id: string;
    type: 'warning' | 'info' | 'success' | 'danger';
    title: string;
    description: string;
    affectedStudents?: string[];
    suggestion?: string;
}

export interface GradeDistribution {
    grade: string;
    count: number;
    percentage: number;
}

interface GradingAssistantProps {
    sectionName: string;
    grades: StudentGradeRow[];
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const insightTypeConfig: Record<string, { color: string; bg: string; border: string; icon: typeof AlertTriangle }> = {
    warning: { color: 'text-amber-700', bg: 'bg-amber-50', border: 'border-amber-200', icon: AlertTriangle },
    info: { color: 'text-blue-700', bg: 'bg-blue-50', border: 'border-blue-200', icon: Lightbulb },
    success: { color: 'text-emerald-700', bg: 'bg-emerald-50', border: 'border-emerald-200', icon: CheckCircle2 },
    danger: { color: 'text-red-700', bg: 'bg-red-50', border: 'border-red-200', icon: AlertTriangle },
};

const gradeColors: Record<string, string> = {
    'A+': 'bg-emerald-500', 'A': 'bg-emerald-500',
    'B+': 'bg-blue-500', 'B': 'bg-blue-500',
    'C+': 'bg-amber-500', 'C': 'bg-amber-500',
    'D+': 'bg-orange-500', 'D': 'bg-orange-500',
    'F': 'bg-red-500',
};

// ─────────────────────────────────────────────
// Distribution Bar
// ─────────────────────────────────────────────
function DistributionBar({ distributions }: { distributions: GradeDistribution[] }) {
    return (
        <div className="space-y-2">
            {/* Stacked bar */}
            <div className="flex h-6 rounded-full overflow-hidden">
                {distributions.map((d) => (
                    d.percentage > 0 && (
                        <div
                            key={d.grade}
                            className={cn('flex items-center justify-center text-[9px] text-white font-bold transition-all', gradeColors[d.grade] || 'bg-slate-400')}
                            style={{ width: `${d.percentage}%` }}
                            title={`${d.grade}: ${d.count} SV (${d.percentage.toFixed(1)}%)`}
                        >
                            {d.percentage >= 8 && d.grade}
                        </div>
                    )
                ))}
            </div>
            {/* Legend */}
            <div className="flex flex-wrap gap-2">
                {distributions.filter(d => d.count > 0).map((d) => (
                    <div key={d.grade} className="flex items-center gap-1 text-[10px]">
                        <div className={cn('h-2.5 w-2.5 rounded-sm', gradeColors[d.grade] || 'bg-slate-400')} />
                        <span className="text-slate-600">{d.grade}: {d.count} ({d.percentage.toFixed(0)}%)</span>
                    </div>
                ))}
            </div>
        </div>
    );
}

// ─────────────────────────────────────────────
// Insight Card
// ─────────────────────────────────────────────
function InsightCard({ insight }: { insight: GradeInsight }) {
    const [expanded, setExpanded] = useState(false);
    const config = insightTypeConfig[insight.type] || insightTypeConfig.info;
    const Icon = config.icon;

    return (
        <div className={cn('p-3 rounded-lg border', config.border, config.bg)}>
            <div className="flex items-start gap-2">
                <Icon className={cn('h-4 w-4 mt-0.5 shrink-0', config.color)} />
                <div className="flex-1 min-w-0">
                    <h5 className={cn('text-xs font-semibold', config.color)}>{insight.title}</h5>
                    <p className="text-[11px] text-slate-600 mt-0.5">{insight.description}</p>
                    {insight.suggestion && (
                        <div className="flex items-start gap-1.5 mt-1.5">
                            <Sparkles className="h-3 w-3 text-indigo-500 mt-0.5 shrink-0" />
                            <span className="text-[10px] text-indigo-600">{insight.suggestion}</span>
                        </div>
                    )}
                    {insight.affectedStudents && insight.affectedStudents.length > 0 && (
                        <button
                            className="text-[10px] text-slate-400 hover:text-slate-600 mt-1 flex items-center gap-1"
                            onClick={() => setExpanded(!expanded)}
                        >
                            <Eye className="h-3 w-3" />
                            {expanded ? 'Ẩn' : `Xem ${insight.affectedStudents.length} SV`}
                            <ChevronRight className={cn('h-3 w-3 transition-transform', expanded && 'rotate-90')} />
                        </button>
                    )}
                    {expanded && insight.affectedStudents && (
                        <div className="flex flex-wrap gap-1 mt-1">
                            {insight.affectedStudents.map(s => (
                                <code key={s} className="text-[9px] px-1.5 py-0.5 bg-white/70 rounded text-slate-600 font-mono">{s}</code>
                            ))}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function GradingAssistant({
    sectionName,
    grades,
    className,
}: GradingAssistantProps) {
    const stats = useMemo(() => {
        const scored = grades.filter(g => g.totalScore !== null);
        const total = scored.length;
        if (total === 0) return null;

        const scores = scored.map(g => g.totalScore!);
        const avg = scores.reduce((s, v) => s + v, 0) / total;
        const max = Math.max(...scores);
        const min = Math.min(...scores);
        const passed = scored.filter(g => (g.totalScore ?? 0) >= 4.0).length;
        const failed = total - passed;

        // Grade distribution
        const gradeCounts: Record<string, number> = {};
        const gradeOrder = ['A+', 'A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'F'];
        gradeOrder.forEach(g => { gradeCounts[g] = 0; });
        scored.forEach(g => {
            const letter = g.letterGrade || 'F';
            if (gradeCounts[letter] !== undefined) gradeCounts[letter]++;
            else gradeCounts['F']++;
        });

        const distributions: GradeDistribution[] = gradeOrder.map(g => ({
            grade: g,
            count: gradeCounts[g],
            percentage: total > 0 ? (gradeCounts[g] / total) * 100 : 0,
        }));

        return { total, avg, max, min, passed, failed, distributions, scores };
    }, [grades]);

    const insights = useMemo((): GradeInsight[] => {
        if (!stats) return [];
        const results: GradeInsight[] = [];

        // High fail rate
        const failRate = stats.failed / stats.total;
        if (failRate > 0.3) {
            results.push({
                id: 'high-fail',
                type: 'danger',
                title: `Tỷ lệ rớt cao: ${(failRate * 100).toFixed(0)}%`,
                description: `${stats.failed}/${stats.total} sinh viên không đạt yêu cầu.`,
                affectedStudents: grades.filter(g => (g.totalScore ?? 0) < 4.0).map(g => g.studentCode),
                suggestion: 'Xem xét điều chỉnh phương pháp giảng dạy hoặc tổ chức phụ đạo cho các SV yếu.',
            });
        }

        // Score anomalies (big gap between midterm and final)
        const anomalies = grades.filter(g => {
            const mid = g.midterm1Score ?? g.midterm2Score;
            if (mid === null || g.finalScore === null) return false;
            return Math.abs(mid - g.finalScore) > 3;
        });
        if (anomalies.length > 0) {
            results.push({
                id: 'score-anomaly',
                type: 'warning',
                title: `${anomalies.length} SV có chênh lệch điểm bất thường`,
                description: 'Điểm giữa kỳ và cuối kỳ lệch nhau > 3 điểm.',
                affectedStudents: anomalies.map(a => a.studentCode),
                suggestion: 'Kiểm tra lại bài thi hoặc liên hệ SV để tìm hiểu nguyên nhân.',
            });
        }

        // Missing grades
        const missing = grades.filter(g => g.totalScore === null);
        if (missing.length > 0) {
            results.push({
                id: 'missing-grades',
                type: 'info',
                title: `${missing.length} SV chưa có điểm tổng kết`,
                description: 'Một số sinh viên vẫn chưa được nhập đầy đủ điểm.',
                affectedStudents: missing.map(m => m.studentCode),
            });
        }

        // Good performance
        const excellentCount = grades.filter(g => (g.totalScore ?? 0) >= 8.5).length;
        if (excellentCount > 0) {
            results.push({
                id: 'excellent',
                type: 'success',
                title: `${excellentCount} SV đạt loại giỏi trở lên`,
                description: `${((excellentCount / stats.total) * 100).toFixed(0)}% lớp đạt điểm xuất sắc (≥ 8.5).`,
                affectedStudents: grades.filter(g => (g.totalScore ?? 0) >= 8.5).map(g => g.studentCode),
            });
        }

        // Attendance impact
        const lowAttendance = grades.filter(g =>
            g.attendanceScore !== null && g.attendanceScore < 5 && (g.totalScore ?? 10) < 5
        );
        if (lowAttendance.length > 0) {
            results.push({
                id: 'attendance-impact',
                type: 'warning',
                title: `${lowAttendance.length} SV điểm chuyên cần thấp + kết quả kém`,
                description: 'Các SV này có điểm chuyên cần < 5 và điểm tổng kết cũng dưới 5.',
                affectedStudents: lowAttendance.map(s => s.studentCode),
                suggestion: 'Cân nhắc gửi cảnh báo sớm hoặc liên hệ cố vấn học tập.',
            });
        }

        return results;
    }, [grades, stats]);

    if (!stats || stats.total === 0) {
        return (
            <Card className={className}>
                <CardContent className="py-8 text-center">
                    <BarChart3 className="h-10 w-10 mx-auto mb-3 text-slate-300" />
                    <p className="text-slate-500">Chưa có dữ liệu điểm để phân tích</p>
                </CardContent>
            </Card>
        );
    }

    return (
        <div className={cn('space-y-4', className)}>
            {/* Header */}
            <div>
                <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                    <PieChart className="h-4 w-4 text-indigo-500" />
                    Trợ lý chấm điểm AI
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">{sectionName} • {stats.total} sinh viên đã có điểm</p>
            </div>

            {/* Summary stats */}
            <div className="grid grid-cols-4 gap-2">
                <Card className="bg-gradient-to-br from-blue-50 to-indigo-50/30 border-blue-100">
                    <CardContent className="p-3 text-center">
                        <p className="text-lg font-bold text-blue-700">{stats.avg.toFixed(1)}</p>
                        <p className="text-[10px] text-slate-500">Trung bình</p>
                    </CardContent>
                </Card>
                <Card className="bg-gradient-to-br from-emerald-50 to-green-50/30 border-emerald-100">
                    <CardContent className="p-3 text-center">
                        <p className="text-lg font-bold text-emerald-700">{stats.max.toFixed(1)}</p>
                        <p className="text-[10px] text-slate-500">Cao nhất</p>
                    </CardContent>
                </Card>
                <Card className="bg-gradient-to-br from-red-50 to-rose-50/30 border-red-100">
                    <CardContent className="p-3 text-center">
                        <p className="text-lg font-bold text-red-700">{stats.min.toFixed(1)}</p>
                        <p className="text-[10px] text-slate-500">Thấp nhất</p>
                    </CardContent>
                </Card>
                <Card className="bg-gradient-to-br from-amber-50 to-yellow-50/30 border-amber-100">
                    <CardContent className="p-3 text-center">
                        <p className="text-lg font-bold text-amber-700">{((stats.passed / stats.total) * 100).toFixed(0)}%</p>
                        <p className="text-[10px] text-slate-500">Tỷ lệ đạt</p>
                    </CardContent>
                </Card>
            </div>

            {/* Distribution */}
            <Card>
                <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-2">
                        <BarChart3 className="h-4 w-4 text-indigo-500" />
                        Phân bố điểm
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <DistributionBar distributions={stats.distributions} />
                </CardContent>
            </Card>

            {/* AI Insights */}
            {insights.length > 0 && (
                <div>
                    <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                        <Sparkles className="h-3.5 w-3.5 text-violet-500" />
                        Phân tích AI ({insights.length})
                    </h4>
                    <div className="space-y-2">
                        {insights.map(insight => (
                            <InsightCard key={insight.id} insight={insight} />
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}

export default GradingAssistant;
