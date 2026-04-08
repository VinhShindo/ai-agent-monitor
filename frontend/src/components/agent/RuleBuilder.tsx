import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '@/components/ui/dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import {
    Settings, Plus, Pencil, Trash2, Zap, Shield, Play, Pause,
    Clock, AlertTriangle, CheckCircle2, Activity, Power,
    ChevronRight, Eye, Rocket, RefreshCw
} from 'lucide-react';
import { useState } from 'react';
import { toast } from 'sonner';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export type RuleMode = 'manual' | 'assisted' | 'autopilot';
export type TriggerType = 'event_based' | 'schedule' | 'threshold';

export interface AutomationRule {
    id: number;
    name: string;
    ruleType: string;
    triggerType: TriggerType;
    triggerCondition: Record<string, any>;
    actionType: string;
    actionConfig: Record<string, any>;
    requiresApproval: boolean;
    mode: RuleMode;
    isActive: boolean;
    runCount: number;
    maxRunsPerDay: number;
    lastRunAt?: string;
    createdAt: string;
}

export interface RuleLog {
    id: number;
    ruleId: number;
    triggerEvent?: Record<string, any>;
    actionTaken?: Record<string, any>;
    result: string;
    createdAt: string;
}

interface RuleBuilderProps {
    rules: AutomationRule[];
    onCreateRule?: (rule: Partial<AutomationRule>) => void;
    onUpdateRule?: (id: number, updates: Partial<AutomationRule>) => void;
    onDeleteRule?: (id: number) => void;
    onToggleActive?: (id: number, active: boolean) => void;
    onFetchLogs?: (ruleId: number) => Promise<RuleLog[]>;
    className?: string;
}

// ─────────────────────────────────────────────
// Mode Badge Config
// ─────────────────────────────────────────────
const modeConfig: Record<RuleMode, { label: string; icon: typeof Shield; color: string; bgColor: string; description: string }> = {
    manual: {
        label: 'Thủ công',
        icon: Shield,
        color: 'text-slate-600',
        bgColor: 'bg-slate-100',
        description: 'Chỉ gợi ý, không tự động thực hiện',
    },
    assisted: {
        label: 'Hỗ trợ',
        icon: AlertTriangle,
        color: 'text-amber-600',
        bgColor: 'bg-amber-50',
        description: 'Tự động tạo, cần phê duyệt trước khi thực hiện',
    },
    autopilot: {
        label: 'Tự động',
        icon: Rocket,
        color: 'text-emerald-600',
        bgColor: 'bg-emerald-50',
        description: 'Hoàn toàn tự động, không cần phê duyệt',
    },
};

const triggerLabels: Record<string, string> = {
    event_based: 'Kích hoạt bởi sự kiện',
    schedule: 'Theo lịch trình',
    threshold: 'Vượt ngưỡng',
};

const actionLabels: Record<string, string> = {
    send_notification: 'Gửi thông báo',
    send_reminder: 'Gửi nhắc nhở',
    create_review_quiz: 'Tạo quiz ôn tập',
    send_warning: 'Cảnh báo vắng học',
    calculate_gpa: 'Tính GPA',
    register_course: 'Đăng ký môn học',
    custom: 'Tùy chỉnh',
};

// ─────────────────────────────────────────────
// Rule Card
// ─────────────────────────────────────────────
function RuleCard({
    rule,
    onEdit,
    onDelete,
    onToggle,
    onViewLogs,
}: {
    rule: AutomationRule;
    onEdit?: () => void;
    onDelete?: () => void;
    onToggle?: (active: boolean) => void;
    onViewLogs?: () => void;
}) {
    const mode = modeConfig[rule.mode] || modeConfig.manual;
    const ModeIcon = mode.icon;

    return (
        <Card className={cn(
            'transition-all duration-200 group',
            rule.isActive
                ? 'hover:shadow-md border-slate-200'
                : 'opacity-60 border-dashed border-slate-300'
        )}>
            <CardContent className="p-4">
                {/* Header */}
                <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-3">
                        <div className={cn('h-10 w-10 rounded-lg flex items-center justify-center', mode.bgColor)}>
                            <Zap className={cn('h-5 w-5', mode.color)} />
                        </div>
                        <div>
                            <h4 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                                {rule.name}
                                <Badge variant="outline" className={cn('text-[10px]', mode.bgColor, mode.color)}>
                                    <ModeIcon className="h-2.5 w-2.5 mr-1" />
                                    {mode.label}
                                </Badge>
                            </h4>
                            <p className="text-xs text-slate-500 mt-0.5">
                                {triggerLabels[rule.triggerType] || rule.triggerType}
                                {' → '}
                                {actionLabels[rule.actionType] || rule.actionType}
                            </p>
                        </div>
                    </div>
                    <Switch
                        checked={rule.isActive}
                        onCheckedChange={(checked) => onToggle?.(checked)}
                    />
                </div>

                {/* Trigger details */}
                <div className="bg-slate-50 rounded-lg p-2.5 mb-3 text-xs">
                    <div className="flex items-center gap-1.5 text-slate-600 mb-1">
                        <Settings className="h-3 w-3" />
                        <span className="font-medium">Điều kiện kích hoạt:</span>
                    </div>
                    <div className="text-slate-500 ml-4.5 pl-1">
                        {Object.entries(rule.triggerCondition).map(([key, val]) => (
                            <span key={key} className="inline-block mr-2">
                                <code className="text-violet-600 bg-violet-50 px-1 rounded">
                                    {key}
                                </code>
                                <span className="mx-1">=</span>
                                <code className="text-blue-600 bg-blue-50 px-1 rounded">
                                    {typeof val === 'object' ? JSON.stringify(val) : String(val)}
                                </code>
                            </span>
                        ))}
                    </div>
                </div>

                {/* Stats & Actions */}
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4 text-xs text-slate-400">
                        <span className="flex items-center gap-1">
                            <Activity className="h-3 w-3" />
                            {rule.runCount} lần chạy
                        </span>
                        {rule.lastRunAt && (
                            <span className="flex items-center gap-1">
                                <Clock className="h-3 w-3" />
                                {new Date(rule.lastRunAt).toLocaleDateString('vi-VN')}
                            </span>
                        )}
                        <span>Max: {rule.maxRunsPerDay}/ngày</span>
                    </div>
                    <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        {onViewLogs && (
                            <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onViewLogs}>
                                <Eye className="h-3.5 w-3.5" />
                            </Button>
                        )}
                        {onEdit && (
                            <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onEdit}>
                                <Pencil className="h-3.5 w-3.5" />
                            </Button>
                        )}
                        {onDelete && (
                            <Button variant="ghost" size="icon" className="h-7 w-7 text-red-500 hover:text-red-600" onClick={onDelete}>
                                <Trash2 className="h-3.5 w-3.5" />
                            </Button>
                        )}
                    </div>
                </div>
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────
// New Rule Dialog
// ─────────────────────────────────────────────
function NewRuleDialog({
    open,
    onOpenChange,
    onSubmit,
}: {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    onSubmit: (rule: Partial<AutomationRule>) => void;
}) {
    const [name, setName] = useState('');
    const [mode, setMode] = useState<RuleMode>('assisted');
    const [triggerType, setTriggerType] = useState<TriggerType>('event_based');
    const [actionType, setActionType] = useState('send_notification');
    const [triggerEvent, setTriggerEvent] = useState('');
    const [maxRuns, setMaxRuns] = useState(10);

    const handleSubmit = () => {
        if (!name.trim()) {
            toast.error('Vui lòng nhập tên quy tắc');
            return;
        }
        onSubmit({
            name,
            mode,
            triggerType,
            actionType,
            triggerCondition: { event: triggerEvent || 'custom' },
            actionConfig: {},
            requiresApproval: mode !== 'autopilot',
            isActive: true,
            maxRunsPerDay: maxRuns,
        });
        // Reset
        setName('');
        setMode('assisted');
        setTriggerEvent('');
        onOpenChange(false);
    };

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="max-w-lg">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2">
                        <Zap className="h-5 w-5 text-violet-500" />
                        Tạo quy tắc tự động
                    </DialogTitle>
                    <DialogDescription>
                        Quy tắc sẽ tự động thực hiện hành động khi điều kiện được kích hoạt
                    </DialogDescription>
                </DialogHeader>

                <div className="space-y-4 py-2">
                    <div className="space-y-2">
                        <Label htmlFor="rule-name">Tên quy tắc</Label>
                        <Input
                            id="rule-name"
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            placeholder="VD: Nhắc nhở bài tập sắp đến hạn"
                        />
                    </div>

                    <div className="space-y-2">
                        <Label>Chế độ hoạt động</Label>
                        <div className="grid grid-cols-3 gap-2">
                            {(Object.entries(modeConfig) as [RuleMode, typeof modeConfig.manual][]).map(([key, config]) => {
                                const MIcon = config.icon;
                                return (
                                    <button
                                        key={key}
                                        className={cn(
                                            'p-3 rounded-lg border-2 text-left transition-all',
                                            mode === key
                                                ? 'border-violet-500 bg-violet-50'
                                                : 'border-slate-200 hover:border-slate-300'
                                        )}
                                        onClick={() => setMode(key)}
                                    >
                                        <div className="flex items-center gap-1.5 mb-1">
                                            <MIcon className={cn('h-3.5 w-3.5', config.color)} />
                                            <span className="text-xs font-semibold">{config.label}</span>
                                        </div>
                                        <p className="text-[10px] text-slate-500 leading-tight">{config.description}</p>
                                    </button>
                                );
                            })}
                        </div>
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-2">
                            <Label>Loại kích hoạt</Label>
                            <Select value={triggerType} onValueChange={(v) => setTriggerType(v as TriggerType)}>
                                <SelectTrigger>
                                    <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                    <SelectItem value="event_based">Sự kiện</SelectItem>
                                    <SelectItem value="schedule">Lịch trình</SelectItem>
                                    <SelectItem value="threshold">Vượt ngưỡng</SelectItem>
                                </SelectContent>
                            </Select>
                        </div>

                        <div className="space-y-2">
                            <Label>Hành động</Label>
                            <Select value={actionType} onValueChange={setActionType}>
                                <SelectTrigger>
                                    <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                    <SelectItem value="send_notification">Gửi thông báo</SelectItem>
                                    <SelectItem value="send_reminder">Gửi nhắc nhở</SelectItem>
                                    <SelectItem value="send_warning">Cảnh báo vắng</SelectItem>
                                    <SelectItem value="create_review_quiz">Tạo quiz ôn tập</SelectItem>
                                    <SelectItem value="custom">Tùy chỉnh</SelectItem>
                                </SelectContent>
                            </Select>
                        </div>
                    </div>

                    <div className="space-y-2">
                        <Label htmlFor="trigger-event">Sự kiện kích hoạt</Label>
                        <Input
                            id="trigger-event"
                            value={triggerEvent}
                            onChange={(e) => setTriggerEvent(e.target.value)}
                            placeholder="VD: deadline_approaching, grade_below_threshold"
                        />
                    </div>

                    <div className="space-y-2">
                        <Label htmlFor="max-runs">Giới hạn chạy/ngày</Label>
                        <Input
                            id="max-runs"
                            type="number"
                            value={maxRuns}
                            onChange={(e) => setMaxRuns(parseInt(e.target.value) || 10)}
                            min={1}
                            max={100}
                        />
                    </div>
                </div>

                <DialogFooter>
                    <Button variant="outline" onClick={() => onOpenChange(false)}>
                        Hủy
                    </Button>
                    <Button onClick={handleSubmit} className="gap-1.5">
                        <Plus className="h-4 w-4" /> Tạo quy tắc
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    );
}

// ─────────────────────────────────────────────
// Rule Logs Dialog
// ─────────────────────────────────────────────
function RuleLogsDialog({
    open,
    onOpenChange,
    ruleName,
    logs,
    isLoading,
}: {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    ruleName: string;
    logs: RuleLog[];
    isLoading: boolean;
}) {
    const resultConfig: Record<string, { label: string; color: string; bg: string }> = {
        success: { label: 'Thành công', color: 'text-emerald-700', bg: 'bg-emerald-50' },
        pending_approval: { label: 'Chờ duyệt', color: 'text-amber-700', bg: 'bg-amber-50' },
        initiated: { label: 'Đã khởi tạo', color: 'text-blue-700', bg: 'bg-blue-50' },
        failed: { label: 'Thất bại', color: 'text-red-700', bg: 'bg-red-50' },
        error: { label: 'Lỗi', color: 'text-red-700', bg: 'bg-red-50' },
    };

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="max-w-lg max-h-[80vh]">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2">
                        <Activity className="h-5 w-5 text-violet-500" />
                        Lịch sử thực thi: {ruleName}
                    </DialogTitle>
                    <DialogDescription>
                        {logs.length} lần thực thi được ghi nhận
                    </DialogDescription>
                </DialogHeader>

                <ScrollArea className="max-h-[50vh]">
                    {isLoading ? (
                        <div className="py-8 text-center text-slate-400">
                            <RefreshCw className="h-6 w-6 mx-auto mb-2 animate-spin" />
                            <p className="text-sm">Đang tải...</p>
                        </div>
                    ) : logs.length === 0 ? (
                        <div className="py-8 text-center text-slate-400">
                            <Clock className="h-8 w-8 mx-auto mb-2 opacity-30" />
                            <p className="text-sm">Chưa có lịch sử thực thi</p>
                        </div>
                    ) : (
                        <div className="space-y-3 pr-2">
                            {logs.map((log) => {
                                const result = resultConfig[log.result] || resultConfig.error;
                                return (
                                    <div key={log.id} className="p-3 rounded-lg border bg-white hover:bg-slate-50/50 transition-colors">
                                        <div className="flex items-center justify-between mb-2">
                                            <Badge variant="outline" className={cn('text-[10px]', result.bg, result.color)}>
                                                {result.label}
                                            </Badge>
                                            <span className="text-[10px] text-slate-400">
                                                {new Date(log.createdAt).toLocaleString('vi-VN', {
                                                    hour: '2-digit', minute: '2-digit',
                                                    day: '2-digit', month: '2-digit', year: 'numeric'
                                                })}
                                            </span>
                                        </div>
                                        {log.triggerEvent && Object.keys(log.triggerEvent).length > 0 && (
                                            <div className="text-xs mb-1.5">
                                                <span className="text-slate-500 font-medium">Sự kiện: </span>
                                                <code className="text-violet-600 bg-violet-50 px-1 py-0.5 rounded text-[10px]">
                                                    {JSON.stringify(log.triggerEvent)}
                                                </code>
                                            </div>
                                        )}
                                        {log.actionTaken && Object.keys(log.actionTaken).length > 0 && (
                                            <div className="text-xs">
                                                <span className="text-slate-500 font-medium">Hành động: </span>
                                                <code className="text-blue-600 bg-blue-50 px-1 py-0.5 rounded text-[10px]">
                                                    {JSON.stringify(log.actionTaken)}
                                                </code>
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </ScrollArea>
            </DialogContent>
        </Dialog>
    );
}

// ─────────────────────────────────────────────
// Main RuleBuilder Component
// ─────────────────────────────────────────────
export function RuleBuilder({
    rules,
    onCreateRule,
    onUpdateRule,
    onDeleteRule,
    onToggleActive,
    onFetchLogs,
    className,
}: RuleBuilderProps) {
    const [showNewDialog, setShowNewDialog] = useState(false);
    const [logsDialogOpen, setLogsDialogOpen] = useState(false);
    const [selectedRuleName, setSelectedRuleName] = useState('');
    const [selectedLogs, setSelectedLogs] = useState<RuleLog[]>([]);
    const [logsLoading, setLogsLoading] = useState(false);
    const activeRules = rules.filter(r => r.isActive);
    const inactiveRules = rules.filter(r => !r.isActive);

    const handleViewLogs = async (rule: AutomationRule) => {
        setSelectedRuleName(rule.name);
        setLogsDialogOpen(true);
        setSelectedLogs([]);
        if (onFetchLogs) {
            setLogsLoading(true);
            try {
                const logs = await onFetchLogs(rule.id);
                setSelectedLogs(logs);
            } catch {
                console.error('Failed to fetch logs');
            } finally {
                setLogsLoading(false);
            }
        }
    };

    return (
        <div className={cn('space-y-4', className)}>
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <Settings className="h-4 w-4 text-violet-500" />
                        Quy tắc tự động ({rules.length})
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                        {activeRules.length} đang hoạt động • {inactiveRules.length} tạm dừng
                    </p>
                </div>
                {onCreateRule && (
                    <Button size="sm" className="gap-1.5" onClick={() => setShowNewDialog(true)}>
                        <Plus className="h-3.5 w-3.5" /> Thêm quy tắc
                    </Button>
                )}
            </div>

            {/* Mode Legend */}
            <div className="flex gap-4 p-3 rounded-lg bg-slate-50 border">
                {Object.entries(modeConfig).map(([key, config]) => {
                    const MIcon = config.icon;
                    return (
                        <div key={key} className="flex items-center gap-1.5 text-xs">
                            <MIcon className={cn('h-3 w-3', config.color)} />
                            <span className="font-medium">{config.label}:</span>
                            <span className="text-slate-500">{config.description}</span>
                        </div>
                    );
                })}
            </div>

            {/* Rules List */}
            {rules.length === 0 ? (
                <Card>
                    <CardContent className="py-12 text-center">
                        <Zap className="h-12 w-12 mx-auto mb-3 text-slate-300" />
                        <p className="text-slate-500">Chưa có quy tắc tự động nào</p>
                        <p className="text-xs text-slate-400 mt-1">
                            Tạo quy tắc để Agent tự động xử lý các tác vụ lặp đi lặp lại
                        </p>
                        {onCreateRule && (
                            <Button
                                variant="outline"
                                size="sm"
                                className="mt-4"
                                onClick={() => setShowNewDialog(true)}
                            >
                                <Plus className="h-3.5 w-3.5 mr-1" /> Tạo quy tắc đầu tiên
                            </Button>
                        )}
                    </CardContent>
                </Card>
            ) : (
                <div className="space-y-3">
                    {/* Active rules */}
                    {activeRules.length > 0 && (
                        <div className="space-y-2">
                            {activeRules.map((rule) => (
                                <RuleCard
                                    key={rule.id}
                                    rule={rule}
                                    onEdit={() => onUpdateRule?.(rule.id, {})}
                                    onDelete={() => onDeleteRule?.(rule.id)}
                                    onToggle={(active) => onToggleActive?.(rule.id, active)}
                                    onViewLogs={() => handleViewLogs(rule)}
                                />
                            ))}
                        </div>
                    )}

                    {/* Inactive rules */}
                    {inactiveRules.length > 0 && (
                        <>
                            <Separator />
                            <p className="text-xs text-slate-400 flex items-center gap-1.5">
                                <Pause className="h-3 w-3" />
                                Tạm dừng ({inactiveRules.length})
                            </p>
                            <div className="space-y-2">
                                {inactiveRules.map((rule) => (
                                    <RuleCard
                                        key={rule.id}
                                        rule={rule}
                                        onEdit={() => onUpdateRule?.(rule.id, {})}
                                        onDelete={() => onDeleteRule?.(rule.id)}
                                        onToggle={(active) => onToggleActive?.(rule.id, active)}
                                        onViewLogs={() => handleViewLogs(rule)}
                                    />
                                ))}
                            </div>
                        </>
                    )}
                </div>
            )}

            {/* New Rule Dialog */}
            <NewRuleDialog
                open={showNewDialog}
                onOpenChange={setShowNewDialog}
                onSubmit={(ruleData) => {
                    onCreateRule?.(ruleData);
                }}
            />

            {/* Rule Logs Dialog */}
            <RuleLogsDialog
                open={logsDialogOpen}
                onOpenChange={setLogsDialogOpen}
                ruleName={selectedRuleName}
                logs={selectedLogs}
                isLoading={logsLoading}
            />
        </div>
    );
}

export default RuleBuilder;
