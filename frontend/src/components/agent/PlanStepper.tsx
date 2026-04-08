import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import {
    Check, Clock, Loader2, AlertCircle, SkipForward,
    ChevronDown, ChevronUp, Play, Pause, RotateCcw,
    Sparkles, Eye, ClipboardList, Repeat, CheckCircle2,
    PauseCircle, XCircle, FilePenLine, Ban
} from 'lucide-react';
import { useState } from 'react';

export type StepStatus = 'pending' | 'running' | 'done' | 'blocked' | 'skipped' | 'failed';

export interface PlanStep {
    id: number;
    title: string;
    description?: string;
    status: StepStatus;
    reason?: string;
    evidence?: any[];
    action?: any;
    startedAt?: string;
    completedAt?: string;
    estimatedDuration?: string;
}

export interface Plan {
    id: number;
    title: string;
    description?: string;
    planType: string;
    steps: PlanStep[];
    currentStep: number;
    status: 'draft' | 'active' | 'paused' | 'completed' | 'failed' | 'cancelled';
    progress: number;
    canSimulate?: boolean;
}

interface PlanStepperProps {
    plan: Plan;
    onStepAction?: (stepId: number, action: 'skip' | 'retry' | 'view_evidence') => void;
    onSimulate?: () => void;
    onPause?: () => void;
    onResume?: () => void;
    onCancel?: () => void;
    isCompact?: boolean;
    showActions?: boolean;
    className?: string;
}

const statusConfig: Record<StepStatus, { icon: typeof Check; color: string; bgColor: string; label: string }> = {
    pending: {
        icon: Clock,
        color: 'text-slate-400',
        bgColor: 'bg-slate-100',
        label: 'Chờ xử lý'
    },
    running: {
        icon: Loader2,
        color: 'text-blue-500',
        bgColor: 'bg-blue-100',
        label: 'Đang thực hiện'
    },
    done: {
        icon: Check,
        color: 'text-emerald-500',
        bgColor: 'bg-emerald-100',
        label: 'Hoàn thành'
    },
    blocked: {
        icon: AlertCircle,
        color: 'text-amber-500',
        bgColor: 'bg-amber-100',
        label: 'Bị chặn'
    },
    skipped: {
        icon: SkipForward,
        color: 'text-slate-400',
        bgColor: 'bg-slate-100',
        label: 'Bỏ qua'
    },
    failed: {
        icon: AlertCircle,
        color: 'text-red-500',
        bgColor: 'bg-red-100',
        label: 'Thất bại'
    },
};

const planStatusConfig: Record<Plan['status'], { label: string; icon: typeof Check; className: string }> = {
    active: { label: 'Đang thực thi', icon: Repeat, className: 'border-blue-200 bg-blue-50 text-blue-700' },
    completed: { label: 'Hoàn thành', icon: CheckCircle2, className: 'border-emerald-200 bg-emerald-50 text-emerald-700' },
    paused: { label: 'Tạm dừng', icon: PauseCircle, className: 'border-amber-200 bg-amber-50 text-amber-700' },
    failed: { label: 'Thất bại', icon: XCircle, className: 'border-red-200 bg-red-50 text-red-700' },
    draft: { label: 'Nháp', icon: FilePenLine, className: 'border-slate-200 bg-slate-50 text-slate-700' },
    cancelled: { label: 'Đã hủy', icon: Ban, className: 'border-slate-200 bg-slate-50 text-slate-700' },
};

export function PlanStepper({
    plan,
    onStepAction,
    onSimulate,
    onPause,
    onResume,
    onCancel,
    isCompact = false,
    showActions = true,
    className,
}: PlanStepperProps) {
    const [expandedStep, setExpandedStep] = useState<number | null>(null);
    const [showAllSteps, setShowAllSteps] = useState(!isCompact || plan.steps.length <= 4);
    const planState = planStatusConfig[plan.status];
    const PlanStateIcon = planState.icon;

    const displaySteps = showAllSteps ? plan.steps : plan.steps.slice(0, 3);
    const hiddenCount = plan.steps.length - 3;

    return (
        <div className={cn('rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden', className)}>
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100 bg-slate-50/50">
                <div className="flex items-center gap-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
                        <ClipboardList className="h-4 w-4" />
                    </div>
                    <div>
                        <h3 className="text-sm font-semibold text-slate-900">{plan.title}</h3>
                        <p className="text-xs text-slate-500">
                            Bước {plan.currentStep + 1}/{plan.steps.length} • {Math.round(plan.progress)}% hoàn thành
                        </p>
                    </div>
                </div>

                {/* Plan status badge */}
                <Badge
                    variant="outline"
                    className={cn('text-[10px] flex items-center gap-1', planState.className)}
                >
                    <PlanStateIcon className="h-3 w-3" />
                    {planState.label}
                </Badge>
            </div>

            {/* Progress bar */}
            <div className="h-1 bg-slate-100">
                <div
                    className="h-full bg-gradient-to-r from-primary to-primary/70 transition-all duration-500"
                    style={{ width: `${plan.progress}%` }}
                />
            </div>

            {/* Steps */}
            <div className="p-4 space-y-2">
                {displaySteps.map((step, index) => {
                    const config = statusConfig[step.status];
                    const Icon = config.icon;
                    const isExpanded = expandedStep === step.id;
                    const isCurrentStep = index === plan.currentStep;

                    return (
                        <div
                            key={step.id}
                            className={cn(
                                'relative flex gap-3 p-3 rounded-xl transition-all',
                                isCurrentStep && 'bg-primary/5 border border-primary/20',
                                !isCurrentStep && 'hover:bg-slate-50',
                                step.status === 'done' && 'opacity-70'
                            )}
                        >
                            {/* Step number & status icon */}
                            <div className="flex flex-col items-center">
                                <div className={cn(
                                    'flex h-8 w-8 items-center justify-center rounded-full border-2 transition-all',
                                    step.status === 'done' && 'border-emerald-500 bg-emerald-50',
                                    step.status === 'running' && 'border-blue-500 bg-blue-50',
                                    step.status === 'blocked' && 'border-amber-500 bg-amber-50',
                                    step.status === 'failed' && 'border-red-500 bg-red-50',
                                    step.status === 'pending' && 'border-slate-300 bg-white',
                                    step.status === 'skipped' && 'border-slate-300 bg-slate-50',
                                )}>
                                    <Icon className={cn(
                                        'h-4 w-4',
                                        config.color,
                                        step.status === 'running' && 'animate-spin'
                                    )} />
                                </div>
                                {/* Connecting line */}
                                {index < plan.steps.length - 1 && (
                                    <div className={cn(
                                        'w-0.5 flex-1 mt-1',
                                        step.status === 'done' ? 'bg-emerald-300' : 'bg-slate-200'
                                    )} />
                                )}
                            </div>

                            {/* Step content */}
                            <div className="flex-1 min-w-0">
                                <div className="flex items-center justify-between gap-2">
                                    <div className="flex items-center gap-2">
                                        <h4 className={cn(
                                            'text-sm font-medium',
                                            step.status === 'done' && 'text-slate-500 line-through',
                                            step.status === 'running' && 'text-primary',
                                            step.status === 'pending' && 'text-slate-700',
                                        )}>
                                            {index + 1}. {step.title}
                                        </h4>
                                        <Badge variant="outline" className={cn('text-[9px] h-5', config.bgColor, config.color)}>
                                            {config.label}
                                        </Badge>
                                    </div>

                                    {/* Step actions */}
                                    {showActions && step.status !== 'done' && (
                                        <div className="flex items-center gap-1">
                                            {step.status === 'blocked' && onStepAction && (
                                                <Button
                                                    variant="ghost"
                                                    size="sm"
                                                    className="h-6 px-2 text-xs"
                                                    onClick={() => onStepAction(step.id, 'skip')}
                                                >
                                                    Bỏ qua
                                                </Button>
                                            )}
                                            {step.status === 'failed' && onStepAction && (
                                                <Button
                                                    variant="ghost"
                                                    size="sm"
                                                    className="h-6 px-2 text-xs"
                                                    onClick={() => onStepAction(step.id, 'retry')}
                                                >
                                                    <RotateCcw className="h-3 w-3 mr-1" />
                                                    Thử lại
                                                </Button>
                                            )}
                                            {step.evidence && step.evidence.length > 0 && onStepAction && (
                                                <Button
                                                    variant="ghost"
                                                    size="sm"
                                                    className="h-6 px-2 text-xs"
                                                    onClick={() => onStepAction(step.id, 'view_evidence')}
                                                >
                                                    <Eye className="h-3 w-3 mr-1" />
                                                    Xem
                                                </Button>
                                            )}
                                        </div>
                                    )}
                                </div>

                                {/* Step description */}
                                {step.description && (
                                    <p className="text-xs text-slate-500 mt-1">{step.description}</p>
                                )}

                                {/* Blocked/Failed reason */}
                                {step.reason && (step.status === 'blocked' || step.status === 'failed') && (
                                    <div className={cn(
                                        'mt-2 p-2 rounded-lg text-xs flex items-start gap-1.5',
                                        step.status === 'blocked' && 'bg-amber-50 text-amber-700',
                                        step.status === 'failed' && 'bg-red-50 text-red-700'
                                    )}>
                                        <AlertCircle className="h-3.5 w-3.5 mt-0.5 shrink-0" />
                                        <span>{step.reason}</span>
                                    </div>
                                )}

                                {/* Completion time */}
                                {step.completedAt && (
                                    <p className="text-[10px] text-slate-400 mt-1">
                                        Hoàn thành: {new Date(step.completedAt).toLocaleString('vi-VN')}
                                    </p>
                                )}
                            </div>
                        </div>
                    );
                })}

                {/* Show more/less button */}
                {isCompact && hiddenCount > 0 && (
                    <Button
                        variant="ghost"
                        size="sm"
                        className="w-full text-xs text-slate-500"
                        onClick={() => setShowAllSteps(!showAllSteps)}
                    >
                        {showAllSteps ? (
                            <>
                                <ChevronUp className="h-3.5 w-3.5 mr-1" />
                                Thu gọn
                            </>
                        ) : (
                            <>
                                <ChevronDown className="h-3.5 w-3.5 mr-1" />
                                Xem thêm {hiddenCount} bước
                            </>
                        )}
                    </Button>
                )}
            </div>

            {/* Footer actions */}
            {showActions && (
                <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100 bg-slate-50/30">
                    {plan.canSimulate && onSimulate && (
                        <Button
                            variant="outline"
                            size="sm"
                            className="text-xs"
                            onClick={onSimulate}
                        >
                            <Sparkles className="h-3.5 w-3.5 mr-1" />
                            What-if Simulation
                        </Button>
                    )}

                    <div className="flex items-center gap-2 ml-auto">
                        {plan.status === 'active' && onPause && (
                            <Button variant="outline" size="sm" className="text-xs" onClick={onPause}>
                                <Pause className="h-3.5 w-3.5 mr-1" />
                                Tạm dừng
                            </Button>
                        )}
                        {plan.status === 'paused' && onResume && (
                            <Button variant="outline" size="sm" className="text-xs" onClick={onResume}>
                                <Play className="h-3.5 w-3.5 mr-1" />
                                Tiếp tục
                            </Button>
                        )}
                        {plan.status !== 'completed' && plan.status !== 'cancelled' && onCancel && (
                            <Button variant="ghost" size="sm" className="text-xs text-red-500 hover:text-red-600" onClick={onCancel}>
                                Hủy kế hoạch
                            </Button>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

// Mini version for sidebar/inline display
export function PlanStepperMini({ plan, onClick }: { plan: Plan; onClick?: () => void }) {
    const currentStep = plan.steps[plan.currentStep];
    const config = currentStep ? statusConfig[currentStep.status] : statusConfig.pending;
    const Icon = config.icon;

    return (
        <div
            className="p-3 rounded-xl border border-slate-200 bg-white hover:shadow-sm cursor-pointer transition-all"
            onClick={onClick}
        >
            <div className="flex items-center justify-between mb-2">
                <h4 className="text-xs font-medium text-slate-700 truncate">{plan.title}</h4>
                <Badge variant="outline" className="text-[9px]">
                    {plan.currentStep + 1}/{plan.steps.length}
                </Badge>
            </div>

            <div className="flex items-center gap-2">
                <div className={cn('p-1 rounded-full', config.bgColor)}>
                    <Icon className={cn('h-3 w-3', config.color, currentStep?.status === 'running' && 'animate-spin')} />
                </div>
                <span className="text-[11px] text-slate-500 truncate">
                    {currentStep?.title || 'Chưa bắt đầu'}
                </span>
            </div>

            <div className="mt-2 h-1 bg-slate-100 rounded-full overflow-hidden">
                <div
                    className="h-full bg-primary transition-all"
                    style={{ width: `${plan.progress}%` }}
                />
            </div>
        </div>
    );
}

export default PlanStepper;
