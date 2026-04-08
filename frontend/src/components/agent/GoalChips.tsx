import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import {
    Target, GraduationCap, TrendingUp, Briefcase, BookOpen,
    Plus, Pencil, X, Calendar, AlertCircle, CheckCircle2
} from 'lucide-react';
import { cn } from '@/lib/utils';

export interface Goal {
    id: number;
    title: string;
    type: 'graduation' | 'gpa_target' | 'skill' | 'career' | 'course' | 'custom';
    progress: number;
    status: 'active' | 'paused' | 'completed' | 'failed';
    targetValue?: any;
    currentValue?: any;
    deadline?: string;
    priority?: number;
}

interface GoalChipsProps {
    goals: Goal[];
    maxDisplay?: number;
    onAddGoal?: () => void;
    onEditGoal?: (goal: Goal) => void;
    onRemoveGoal?: (id: number) => void;
    onGoalClick?: (goal: Goal) => void;
    compact?: boolean;
    showAddButton?: boolean;
    className?: string;
}

const goalIcons: Record<Goal['type'], typeof Target> = {
    graduation: GraduationCap,
    gpa_target: TrendingUp,
    skill: BookOpen,
    career: Briefcase,
    course: BookOpen,
    custom: Target,
};

const goalColors: Record<Goal['type'], string> = {
    graduation: 'from-purple-500 to-indigo-500',
    gpa_target: 'from-emerald-500 to-teal-500',
    skill: 'from-blue-500 to-cyan-500',
    career: 'from-orange-500 to-amber-500',
    course: 'from-pink-500 to-rose-500',
    custom: 'from-slate-500 to-gray-500',
};

const statusColors: Record<Goal['status'], string> = {
    active: 'border-emerald-200 bg-emerald-50',
    paused: 'border-amber-200 bg-amber-50',
    completed: 'border-green-200 bg-green-50',
    failed: 'border-red-200 bg-red-50',
};

export function GoalChips({
    goals,
    maxDisplay = 3,
    onAddGoal,
    onEditGoal,
    onRemoveGoal,
    onGoalClick,
    compact = false,
    showAddButton = true,
    className,
}: GoalChipsProps) {
    const displayGoals = goals.slice(0, maxDisplay);
    const remainingCount = goals.length - maxDisplay;

    return (
        <div className={cn('flex flex-wrap gap-2', className)}>
            {displayGoals.map((goal) => {
                const Icon = goalIcons[goal.type] || Target;
                const gradientClass = goalColors[goal.type] || goalColors.custom;

                return (
                    <div
                        key={goal.id}
                        className={cn(
                            'group relative flex items-center gap-2 rounded-full border px-3 py-1.5 transition-all',
                            'hover:shadow-md cursor-pointer',
                            statusColors[goal.status],
                            goal.status === 'completed' && 'opacity-70'
                        )}
                        onClick={() => onGoalClick?.(goal)}
                    >
                        {/* Icon with gradient background */}
                        <div className={cn(
                            'flex h-6 w-6 items-center justify-center rounded-full bg-gradient-to-br text-white',
                            gradientClass
                        )}>
                            <Icon className="h-3.5 w-3.5" />
                        </div>

                        {/* Goal info */}
                        <div className="flex flex-col min-w-0">
                            <span className="text-xs font-medium text-slate-700 truncate max-w-[120px]">
                                {goal.title}
                            </span>
                            {!compact && (
                                <div className="flex items-center gap-1.5">
                                    <div className="w-16 h-1.5 bg-slate-200 rounded-full overflow-hidden">
                                        <div
                                            className={cn(
                                                'h-full rounded-full bg-gradient-to-r transition-all',
                                                gradientClass
                                            )}
                                            style={{ width: `${goal.progress}%` }}
                                        />
                                    </div>
                                    <span className="text-[10px] font-medium text-slate-500">
                                        {Math.round(goal.progress)}%
                                    </span>
                                </div>
                            )}
                        </div>

                        {/* Status indicator */}
                        {goal.status === 'completed' && (
                            <CheckCircle2 className="h-4 w-4 text-green-500" />
                        )}
                        {goal.deadline && goal.status === 'active' && (
                            <Tooltip>
                                <TooltipTrigger asChild>
                                    <Calendar className="h-3.5 w-3.5 text-slate-400" />
                                </TooltipTrigger>
                                <TooltipContent>
                                    <p>Deadline: {new Date(goal.deadline).toLocaleDateString('vi-VN')}</p>
                                </TooltipContent>
                            </Tooltip>
                        )}

                        {/* Action buttons (show on hover) */}
                        <div className="hidden group-hover:flex items-center gap-0.5 ml-1">
                            {onEditGoal && (
                                <button
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        onEditGoal(goal);
                                    }}
                                    className="p-1 rounded-full hover:bg-slate-200 transition-colors"
                                >
                                    <Pencil className="h-3 w-3 text-slate-500" />
                                </button>
                            )}
                            {onRemoveGoal && (
                                <button
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        onRemoveGoal(goal.id);
                                    }}
                                    className="p-1 rounded-full hover:bg-red-100 transition-colors"
                                >
                                    <X className="h-3 w-3 text-red-500" />
                                </button>
                            )}
                        </div>
                    </div>
                );
            })}

            {/* Remaining count badge */}
            {remainingCount > 0 && (
                <Badge variant="outline" className="rounded-full px-3 py-1.5 text-xs">
                    +{remainingCount} more
                </Badge>
            )}

            {/* Add button */}
            {showAddButton && onAddGoal && (
                <Button
                    variant="outline"
                    size="sm"
                    className="rounded-full px-3 py-1.5 h-auto border-dashed text-slate-500 hover:text-primary hover:border-primary"
                    onClick={onAddGoal}
                >
                    <Plus className="h-3.5 w-3.5 mr-1" />
                    <span className="text-xs">Thêm mục tiêu</span>
                </Button>
            )}
        </div>
    );
}

// Compact version for sidebar
export function GoalChipsCompact({ goals, onGoalClick }: { goals: Goal[], onGoalClick?: (goal: Goal) => void }) {
    return (
        <div className="space-y-1.5">
            {goals.slice(0, 3).map((goal) => {
                const Icon = goalIcons[goal.type] || Target;
                const gradientClass = goalColors[goal.type] || goalColors.custom;

                return (
                    <div
                        key={goal.id}
                        className="flex items-center gap-2 p-2 rounded-lg bg-slate-50 hover:bg-slate-100 cursor-pointer transition-colors"
                        onClick={() => onGoalClick?.(goal)}
                    >
                        <div className={cn(
                            'flex h-5 w-5 items-center justify-center rounded-full bg-gradient-to-br text-white',
                            gradientClass
                        )}>
                            <Icon className="h-2.5 w-2.5" />
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="text-xs font-medium text-slate-700 truncate">{goal.title}</p>
                        </div>
                        <Progress value={goal.progress} className="w-12 h-1" />
                        <span className="text-[10px] font-medium text-slate-500 w-8 text-right">
                            {Math.round(goal.progress)}%
                        </span>
                    </div>
                );
            })}
        </div>
    );
}

export default GoalChips;
