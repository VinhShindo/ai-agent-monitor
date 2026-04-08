import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import { Checkbox } from '@/components/ui/checkbox';
import {
    Brain, Target, Clock, CheckCircle2,
    Sparkles, TrendingUp, BookOpen, Calendar,
    Lightbulb, Flame, Trophy, ChevronRight,
    Timer, Star, BarChart3, Zap
} from 'lucide-react';
import { useState, useMemo } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export interface StudyTask {
    id: string;
    title: string;
    description?: string;
    courseCode?: string;
    type: 'assignment' | 'reading' | 'review' | 'practice' | 'exam_prep' | 'project';
    priority: 'high' | 'medium' | 'low';
    estimatedMinutes: number;
    dueDate?: string;
    isCompleted: boolean;
}

export interface WeeklyGoal {
    id: string;
    title: string;
    targetValue: number;
    currentValue: number;
    unit: string;
    icon?: 'study_hours' | 'tasks' | 'courses' | 'gpa';
}

export interface StudyTip {
    id: string;
    title: string;
    content: string;
    category: 'productivity' | 'health' | 'technique' | 'motivation';
}

export interface StudyCoachData {
    weekLabel: string; // eg: "Tuần 6 — 10/02 → 16/02"
    tasks: StudyTask[];
    weeklyGoals: WeeklyGoal[];
    tips: StudyTip[];
    streakDays: number;
    weeklyStudyMinutes: number;
    weeklyTargetMinutes: number;
}

interface StudyCoachProps {
    data: StudyCoachData;
    onToggleTask?: (taskId: string, completed: boolean) => void;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const taskTypeConfig: Record<string, { label: string; color: string; icon: typeof BookOpen }> = {
    assignment: { label: 'Bài tập', color: 'text-blue-600', icon: BookOpen },
    reading: { label: 'Đọc tài liệu', color: 'text-indigo-600', icon: BookOpen },
    review: { label: 'Ôn tập', color: 'text-violet-600', icon: Brain },
    practice: { label: 'Thực hành', color: 'text-teal-600', icon: Zap },
    exam_prep: { label: 'Chuẩn bị thi', color: 'text-red-600', icon: Target },
    project: { label: 'Dự án', color: 'text-amber-600', icon: Star },
};

const priorityConfig: Record<string, { label: string; color: string; bg: string }> = {
    high: { label: 'Cao', color: 'text-red-700', bg: 'bg-red-50 border-red-200' },
    medium: { label: 'Vừa', color: 'text-amber-700', bg: 'bg-amber-50 border-amber-200' },
    low: { label: 'Thấp', color: 'text-slate-600', bg: 'bg-slate-50 border-slate-200' },
};

const tipCategoryConfig: Record<string, { label: string; color: string; icon: typeof Lightbulb }> = {
    productivity: { label: 'Năng suất', color: 'text-blue-600', icon: TrendingUp },
    health: { label: 'Sức khỏe', color: 'text-emerald-600', icon: Sparkles },
    technique: { label: 'Kỹ thuật', color: 'text-violet-600', icon: Brain },
    motivation: { label: 'Động lực', color: 'text-amber-600', icon: Flame },
};

const goalIcons: Record<string, typeof Clock> = {
    study_hours: Clock,
    tasks: CheckCircle2,
    courses: BookOpen,
    gpa: BarChart3,
};

// ─────────────────────────────────────────────
// Task Item
// ─────────────────────────────────────────────
function TaskItem({
    task,
    onToggle,
}: {
    task: StudyTask;
    onToggle?: (completed: boolean) => void;
}) {
    const typeConf = taskTypeConfig[task.type] || taskTypeConfig.assignment;
    const prioConf = priorityConfig[task.priority] || priorityConfig.medium;
    const TypeIcon = typeConf.icon;

    return (
        <div className={cn(
            'flex items-start gap-3 p-3 rounded-lg border transition-all duration-200',
            task.isCompleted ? 'bg-slate-50/50 opacity-60' : 'bg-white hover:shadow-sm',
        )}>
            <Checkbox
                checked={task.isCompleted}
                onCheckedChange={(v) => onToggle?.(!!v)}
                className="mt-0.5"
            />
            <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                    <h5 className={cn(
                        'text-sm font-medium',
                        task.isCompleted ? 'line-through text-slate-400' : 'text-slate-900'
                    )}>
                        {task.title}
                    </h5>
                    <Badge variant="outline" className={cn('text-[9px] h-4 px-1', prioConf.bg, prioConf.color)}>
                        {prioConf.label}
                    </Badge>
                </div>
                {task.description && (
                    <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">{task.description}</p>
                )}
                <div className="flex items-center gap-3 mt-1.5 text-[10px] text-slate-400">
                    <span className="flex items-center gap-1">
                        <TypeIcon className={cn('h-3 w-3', typeConf.color)} />
                        {typeConf.label}
                    </span>
                    {task.courseCode && (
                        <code className="px-1 py-0.5 bg-slate-100 rounded font-mono">{task.courseCode}</code>
                    )}
                    <span className="flex items-center gap-1">
                        <Timer className="h-3 w-3" />
                        {task.estimatedMinutes}p
                    </span>
                    {task.dueDate && (
                        <span className="flex items-center gap-1">
                            <Calendar className="h-3 w-3" />
                            {new Date(task.dueDate).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' })}
                        </span>
                    )}
                </div>
            </div>
        </div>
    );
}

// ─────────────────────────────────────────────
// Goal Card
// ─────────────────────────────────────────────
function GoalCard({ goal }: { goal: WeeklyGoal }) {
    const progress = goal.targetValue > 0
        ? Math.min(100, (goal.currentValue / goal.targetValue) * 100)
        : 0;
    const isComplete = goal.currentValue >= goal.targetValue;
    const GoalIcon = goalIcons[goal.icon || 'tasks'] || CheckCircle2;

    return (
        <div className={cn(
            'p-3 rounded-lg border',
            isComplete ? 'bg-emerald-50/50 border-emerald-200' : 'bg-white'
        )}>
            <div className="flex items-center gap-2 mb-2">
                <div className={cn(
                    'h-6 w-6 rounded flex items-center justify-center',
                    isComplete ? 'bg-emerald-100' : 'bg-slate-100'
                )}>
                    <GoalIcon className={cn('h-3.5 w-3.5', isComplete ? 'text-emerald-600' : 'text-slate-500')} />
                </div>
                <span className="text-xs font-medium text-slate-700">{goal.title}</span>
                {isComplete && <CheckCircle2 className="h-3 w-3 text-emerald-500 ml-auto" />}
            </div>
            <div className="flex items-center gap-2">
                <Progress value={progress} className="h-1.5 flex-1" />
                <span className="text-[10px] text-slate-500 shrink-0">
                    {goal.currentValue}/{goal.targetValue} {goal.unit}
                </span>
            </div>
        </div>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function StudyCoach({
    data,
    onToggleTask,
    className,
}: StudyCoachProps) {
    const [showCompletedTasks, setShowCompletedTasks] = useState(false);
    const [expandedTipId, setExpandedTipId] = useState<string | null>(null);

    const { pendingTasks, completedTasks } = useMemo(() => ({
        pendingTasks: data.tasks.filter(t => !t.isCompleted)
            .sort((a, b) => {
                const pOrder: Record<string, number> = { high: 0, medium: 1, low: 2 };
                return (pOrder[a.priority] ?? 1) - (pOrder[b.priority] ?? 1);
            }),
        completedTasks: data.tasks.filter(t => t.isCompleted),
    }), [data.tasks]);

    const studyProgress = data.weeklyTargetMinutes > 0
        ? Math.min(100, (data.weeklyStudyMinutes / data.weeklyTargetMinutes) * 100)
        : 0;

    const totalEstimatedMinutes = pendingTasks.reduce((s, t) => s + t.estimatedMinutes, 0);

    return (
        <div className={cn('space-y-5', className)}>
            {/* Header */}
            <div className="flex items-start justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <Brain className="h-4 w-4 text-violet-500" />
                        Study Coach AI
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">{data.weekLabel}</p>
                </div>
                {/* Streak badge */}
                {data.streakDays > 0 && (
                    <Badge className="bg-gradient-to-r from-amber-500 to-orange-500 text-white gap-1">
                        <Flame className="h-3 w-3" />
                        {data.streakDays} ngày liên tục
                    </Badge>
                )}
            </div>

            {/* Weekly study progress */}
            <Card className="bg-gradient-to-br from-violet-50/50 to-indigo-50/30 border-violet-100">
                <CardContent className="p-4">
                    <div className="flex items-center gap-4">
                        {/* Circular progress */}
                        <div className="relative h-16 w-16 shrink-0">
                            <svg className="h-16 w-16 -rotate-90" viewBox="0 0 64 64">
                                <circle cx="32" cy="32" r="28" fill="none" stroke="#e2e8f0" strokeWidth="5" />
                                <circle
                                    cx="32" cy="32" r="28" fill="none"
                                    stroke={studyProgress >= 100 ? '#10b981' : '#8b5cf6'}
                                    strokeWidth="5"
                                    strokeDasharray={`${studyProgress * 1.759} 175.9`}
                                    strokeLinecap="round"
                                />
                            </svg>
                            <div className="absolute inset-0 flex items-center justify-center">
                                <span className="text-xs font-bold text-slate-700">{studyProgress.toFixed(0)}%</span>
                            </div>
                        </div>
                        <div className="flex-1">
                            <p className="text-sm font-semibold text-slate-800">Thời gian học tuần này</p>
                            <p className="text-xs text-slate-500">
                                {Math.round(data.weeklyStudyMinutes / 60)}h {data.weeklyStudyMinutes % 60}p /{' '}
                                {Math.round(data.weeklyTargetMinutes / 60)}h mục tiêu
                            </p>
                        </div>
                        <div className="text-right">
                            <p className="text-lg font-bold text-violet-600">{pendingTasks.length}</p>
                            <p className="text-[10px] text-slate-400">việc cần làm</p>
                        </div>
                        <div className="text-right">
                            <p className="text-lg font-bold text-slate-600">~{Math.round(totalEstimatedMinutes / 60)}h</p>
                            <p className="text-[10px] text-slate-400">ước tính</p>
                        </div>
                    </div>
                </CardContent>
            </Card>

            {/* Weekly Goals */}
            {data.weeklyGoals.length > 0 && (
                <div>
                    <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                        <Trophy className="h-3.5 w-3.5 text-amber-500" />
                        Mục tiêu tuần
                    </h4>
                    <div className="grid grid-cols-2 gap-2">
                        {data.weeklyGoals.map((goal) => (
                            <GoalCard key={goal.id} goal={goal} />
                        ))}
                    </div>
                </div>
            )}

            {/* Tasks */}
            <div>
                <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                    <Target className="h-3.5 w-3.5 text-red-500" />
                    Việc cần làm ({pendingTasks.length})
                </h4>
                <div className="space-y-2">
                    {pendingTasks.length === 0 ? (
                        <Card>
                            <CardContent className="py-6 text-center">
                                <Trophy className="h-8 w-8 mx-auto mb-2 text-amber-400" />
                                <p className="text-sm font-medium text-slate-700">Tuyệt vời! Đã hoàn thành tất cả</p>
                                <p className="text-xs text-slate-400 mt-1">Nghỉ ngơi hoặc ôn bài thêm nhé</p>
                            </CardContent>
                        </Card>
                    ) : (
                        pendingTasks.map((task) => (
                            <TaskItem
                                key={task.id}
                                task={task}
                                onToggle={(v) => onToggleTask?.(task.id, v)}
                            />
                        ))
                    )}
                </div>

                {/* Completed tasks toggle */}
                {completedTasks.length > 0 && (
                    <div className="mt-3">
                        <button
                            className="text-xs text-slate-400 hover:text-slate-600 flex items-center gap-1"
                            onClick={() => setShowCompletedTasks(!showCompletedTasks)}
                        >
                            <ChevronRight className={cn(
                                'h-3 w-3 transition-transform',
                                showCompletedTasks && 'rotate-90'
                            )} />
                            {completedTasks.length} việc đã xong
                        </button>
                        {showCompletedTasks && (
                            <div className="space-y-2 mt-2">
                                {completedTasks.map((task) => (
                                    <TaskItem
                                        key={task.id}
                                        task={task}
                                        onToggle={(v) => onToggleTask?.(task.id, v)}
                                    />
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* AI Tips */}
            {data.tips.length > 0 && (
                <div>
                    <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                        <Lightbulb className="h-3.5 w-3.5 text-amber-500" />
                        Gợi ý AI
                    </h4>
                    <div className="space-y-2">
                        {data.tips.map((tip) => {
                            const cat = tipCategoryConfig[tip.category] || tipCategoryConfig.productivity;
                            const CatIcon = cat.icon;
                            const isExpanded = expandedTipId === tip.id;
                            return (
                                <Card key={tip.id} className="hover:shadow-sm transition-shadow">
                                    <CardContent className="p-3">
                                        <button
                                            className="w-full text-left flex items-start gap-2"
                                            onClick={() => setExpandedTipId(isExpanded ? null : tip.id)}
                                        >
                                            <div className={cn(
                                                'h-6 w-6 rounded flex items-center justify-center shrink-0 mt-0.5',
                                                'bg-slate-100'
                                            )}>
                                                <CatIcon className={cn('h-3.5 w-3.5', cat.color)} />
                                            </div>
                                            <div className="flex-1">
                                                <div className="flex items-center gap-2">
                                                    <h5 className="text-xs font-semibold text-slate-800">{tip.title}</h5>
                                                    <Badge variant="outline" className="text-[9px] h-3.5 px-1">
                                                        {cat.label}
                                                    </Badge>
                                                </div>
                                                {isExpanded && (
                                                    <p className="text-[11px] text-slate-500 mt-1.5 leading-relaxed">
                                                        {tip.content}
                                                    </p>
                                                )}
                                            </div>
                                            <ChevronRight className={cn(
                                                'h-3.5 w-3.5 text-slate-300 shrink-0 mt-0.5 transition-transform',
                                                isExpanded && 'rotate-90'
                                            )} />
                                        </button>
                                    </CardContent>
                                </Card>
                            );
                        })}
                    </div>
                </div>
            )}
        </div>
    );
}

export default StudyCoach;
