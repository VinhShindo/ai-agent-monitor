import { cn } from '@/lib/utils';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';


import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import {
    CheckCircle2, Circle, Lock, AlertTriangle,
    ChevronRight, GraduationCap, BookOpen,
    Map, Zap, Star
} from 'lucide-react';
import { useMemo, useState } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type CourseStatus = 'completed' | 'in_progress' | 'available' | 'locked' | 'failed';

export interface DegreeMapCourse {
    courseId: number;
    courseCode: string;
    courseName: string;
    credits: number;
    status: CourseStatus;
    grade?: string;
    gradePoint?: number;
    groupName: string;
    semester?: number; // recommended semester
    prerequisites?: string[]; // course codes
    isElective?: boolean;
}

export interface DegreeMapGroup {
    groupId: string;
    groupName: string;
    creditsRequired: number;
    creditsEarned: number;
    courses: DegreeMapCourse[];
}

interface DegreeMapProps {
    groups: DegreeMapGroup[];
    totalCreditsRequired: number;
    totalCreditsEarned: number;
    gpa: number;
    className?: string;
}

// ─────────────────────────────────────────────
// Status Config
// ─────────────────────────────────────────────
const statusConfig: Record<CourseStatus, {
    label: string;
    color: string;
    bgColor: string;
    borderColor: string;
    icon: typeof CheckCircle2;
}> = {
    completed: {
        label: 'Đã hoàn thành',
        color: 'text-emerald-700',
        bgColor: 'bg-emerald-50',
        borderColor: 'border-emerald-300',
        icon: CheckCircle2,
    },
    in_progress: {
        label: 'Đang học',
        color: 'text-blue-700',
        bgColor: 'bg-blue-50',
        borderColor: 'border-blue-300',
        icon: Zap,
    },
    available: {
        label: 'Có thể đăng ký',
        color: 'text-amber-700',
        bgColor: 'bg-amber-50',
        borderColor: 'border-amber-300',
        icon: Circle,
    },
    locked: {
        label: 'Chưa mở khóa',
        color: 'text-slate-400',
        bgColor: 'bg-slate-50',
        borderColor: 'border-slate-200',
        icon: Lock,
    },
    failed: {
        label: 'Cần học lại',
        color: 'text-red-700',
        bgColor: 'bg-red-50',
        borderColor: 'border-red-300',
        icon: AlertTriangle,
    },
};

// ─────────────────────────────────────────────
// Course Node
// ─────────────────────────────────────────────
function CourseNode({ course }: { course: DegreeMapCourse }) {
    const config = statusConfig[course.status];
    const StatusIcon = config.icon;

    return (
        <TooltipProvider delayDuration={200}>
            <Tooltip>
                <TooltipTrigger asChild>
                    <div className={cn(
                        'relative flex flex-col items-start gap-1 p-3 rounded-lg border-2 w-[180px] min-h-[70px] transition-all duration-200 cursor-default',
                        config.bgColor, config.borderColor,
                        course.status === 'locked' && 'opacity-50',
                        course.status === 'available' && 'hover:shadow-md hover:scale-[1.02]',
                        course.status === 'completed' && 'ring-1 ring-emerald-200'
                    )}>
                        {/* Status icon */}
                        <div className="absolute -top-2 -right-2">
                            <div className={cn('h-5 w-5 rounded-full flex items-center justify-center',
                                course.status === 'completed' ? 'bg-emerald-500' :
                                    course.status === 'in_progress' ? 'bg-blue-500' :
                                        course.status === 'failed' ? 'bg-red-500' :
                                            course.status === 'available' ? 'bg-amber-500' : 'bg-slate-300'
                            )}>
                                <StatusIcon className="h-3 w-3 text-white" />
                            </div>
                        </div>

                        {/* Course code */}
                        <div className="flex items-center gap-1.5 w-full">
                            <code className={cn('text-[11px] font-bold', config.color)}>
                                {course.courseCode}
                            </code>
                            {course.isElective && (
                                <Star className="h-2.5 w-2.5 text-amber-500 fill-amber-500" />
                            )}
                        </div>

                        {/* Course name */}
                        <p className="text-[10px] text-slate-600 leading-tight line-clamp-2">
                            {course.courseName}
                        </p>

                        {/* Bottom row */}
                        <div className="flex items-center justify-between w-full mt-auto">
                            <Badge variant="outline" className="text-[9px] h-4 px-1">
                                {course.credits} TC
                            </Badge>
                            {course.grade && (
                                <Badge className={cn('text-[9px] h-4 px-1',
                                    (course.gradePoint ?? 0) >= 7 ? 'bg-emerald-500' :
                                        (course.gradePoint ?? 0) >= 5 ? 'bg-blue-500' : 'bg-red-500'
                                )}>
                                    {course.grade}
                                </Badge>
                            )}
                        </div>
                    </div>
                </TooltipTrigger>
                <TooltipContent side="top" className="max-w-[250px]">
                    <div className="space-y-1">
                        <p className="font-semibold">{course.courseCode} — {course.courseName}</p>
                        <p className="text-xs">{config.label} • {course.credits} tín chỉ</p>
                        {course.prerequisites && course.prerequisites.length > 0 && (
                            <p className="text-xs text-slate-400">
                                Tiên quyết: {course.prerequisites.join(', ')}
                            </p>
                        )}
                        {course.grade && (
                            <p className="text-xs">Điểm: {course.grade}</p>
                        )}
                    </div>
                </TooltipContent>
            </Tooltip>
        </TooltipProvider>
    );
}

// ─────────────────────────────────────────────
// Group Row
// ─────────────────────────────────────────────
function GroupRow({ group }: { group: DegreeMapGroup }) {
    const [expanded, setExpanded] = useState(true);
    const progress = group.creditsRequired > 0
        ? Math.min(100, (group.creditsEarned / group.creditsRequired) * 100)
        : 0;
    const isComplete = group.creditsEarned >= group.creditsRequired;

    return (
        <div className="space-y-3">
            {/* Group header */}
            <button
                className="flex items-center gap-3 w-full text-left group"
                onClick={() => setExpanded(!expanded)}
            >
                <ChevronRight className={cn(
                    'h-4 w-4 text-slate-400 transition-transform',
                    expanded && 'rotate-90'
                )} />
                <div className="flex-1 flex items-center gap-3">
                    <div className={cn(
                        'h-8 w-8 rounded-md flex items-center justify-center',
                        isComplete ? 'bg-emerald-100' : 'bg-slate-100'
                    )}>
                        {isComplete
                            ? <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                            : <BookOpen className="h-4 w-4 text-slate-500" />
                        }
                    </div>
                    <div className="flex-1">
                        <h4 className="text-sm font-semibold text-slate-800">{group.groupName}</h4>
                        <div className="flex items-center gap-2">
                            <Progress value={progress} className="h-1.5 w-32" />
                            <span className="text-[10px] text-slate-500">
                                {group.creditsEarned}/{group.creditsRequired} TC ({progress.toFixed(0)}%)
                            </span>
                        </div>
                    </div>
                </div>
                {isComplete && (
                    <Badge className="bg-emerald-500 text-[10px]">Hoàn thành</Badge>
                )}
            </button>

            {/* Course grid */}
            {expanded && (
                <div className="ml-11 flex flex-wrap gap-2.5">
                    {group.courses.map((course) => (
                        <CourseNode key={course.courseId} course={course} />
                    ))}
                </div>
            )}
        </div>
    );
}

// ─────────────────────────────────────────────
// Main DegreeMap Component
// ─────────────────────────────────────────────
export function DegreeMap({
    groups,
    totalCreditsRequired,
    totalCreditsEarned,
    gpa,
    className,
}: DegreeMapProps) {
    const stats = useMemo(() => {
        const all = groups.flatMap(g => g.courses);
        return {
            total: all.length,
            completed: all.filter(c => c.status === 'completed').length,
            inProgress: all.filter(c => c.status === 'in_progress').length,
            available: all.filter(c => c.status === 'available').length,
            locked: all.filter(c => c.status === 'locked').length,
            failed: all.filter(c => c.status === 'failed').length,
        };
    }, [groups]);

    const overallProgress = totalCreditsRequired > 0
        ? Math.min(100, (totalCreditsEarned / totalCreditsRequired) * 100)
        : 0;

    return (
        <div className={cn('space-y-5', className)}>
            {/* Header & Stats */}
            <div className="flex items-start justify-between">
                <div>
                    <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                        <Map className="h-5 w-5 text-indigo-500" />
                        Bản đồ CTĐT
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                        {totalCreditsEarned}/{totalCreditsRequired} tín chỉ • GPA: {gpa.toFixed(2)}
                    </p>
                </div>
            </div>

            {/* Progress bar */}
            <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-600 font-medium">Tiến độ chung</span>
                    <span className="text-slate-900 font-bold">{overallProgress.toFixed(1)}%</span>
                </div>
                <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
                    <div
                        className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 transition-all duration-500"
                        style={{ width: `${overallProgress}%` }}
                    />
                </div>
            </div>

            {/* Legend */}
            <div className="flex flex-wrap gap-3 p-3 rounded-lg bg-slate-50 border">
                {Object.entries(statusConfig).map(([key, config]) => {
                    const Icon = config.icon;
                    const count = stats[key as keyof typeof stats] || 0;
                    return (
                        <div key={key} className="flex items-center gap-1.5 text-xs">
                            <div className={cn('h-4 w-4 rounded flex items-center justify-center', config.bgColor)}>
                                <Icon className={cn('h-2.5 w-2.5', config.color)} />
                            </div>
                            <span className="text-slate-600">{config.label}</span>
                            <Badge variant="secondary" className="text-[9px] h-4 px-1">{count}</Badge>
                        </div>
                    );
                })}
            </div>

            {/* Groups */}
            <div className="space-y-5">
                {groups.map((group) => (
                    <GroupRow key={group.groupId} group={group} />
                ))}
            </div>

            {/* Graduation Preview */}
            <Card className={cn(
                'border-2',
                overallProgress >= 100 ? 'border-emerald-300 bg-emerald-50/50' : 'border-indigo-200 bg-indigo-50/30'
            )}>
                <CardContent className="p-4 flex items-center gap-4">
                    <div className={cn(
                        'h-12 w-12 rounded-full flex items-center justify-center',
                        overallProgress >= 100 ? 'bg-emerald-100' : 'bg-indigo-100'
                    )}>
                        <GraduationCap className={cn(
                            'h-6 w-6',
                            overallProgress >= 100 ? 'text-emerald-600' : 'text-indigo-600'
                        )} />
                    </div>
                    <div>
                        <p className="text-sm font-semibold text-slate-900">
                            {overallProgress >= 100
                                ? 'Chúc mừng! Bạn đã hoàn thành yêu cầu CTĐT'
                                : `Còn ${totalCreditsRequired - totalCreditsEarned} tín chỉ để tốt nghiệp`
                            }
                        </p>
                        <p className="text-xs text-slate-500 mt-0.5">
                            {stats.completed} hoàn thành • {stats.inProgress} đang học •{' '}
                            {stats.available} sẵn sàng • {stats.locked} chưa mở
                        </p>
                    </div>
                </CardContent>
            </Card>
        </div>
    );
}

export default DegreeMap;
