import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
    Dialog,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogFooter,
} from '@/components/ui/dialog';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import {
    AlertDialog,
    AlertDialogAction,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import {
    Target,
    Plus,
    TrendingUp,
    GraduationCap,
    BookOpen,
    Briefcase,
    Star,
    CheckCircle2,
    AlertTriangle,
    Clock,
    Pencil,
    Trash2,
    Flag,
    RefreshCw,
    Trophy,
    BarChart3,
} from 'lucide-react';
import { useState, useEffect } from 'react';
import { agentService } from '@/services/agent.service';
import { studentService } from '@/services/student.service';
import type { Goal } from '@/components/agent/GoalChips';
import { toast } from 'sonner';

// ─── Types ────────────────────────────────────────────────
type GoalType = Goal['type'];

const GOAL_TYPE_OPTIONS: { value: GoalType; label: string; icon: typeof Target; color: string }[] = [
    { value: 'gpa_target', label: 'Mục tiêu GPA', icon: TrendingUp, color: 'text-emerald-600' },
    { value: 'graduation', label: 'Tốt nghiệp đúng hạn', icon: GraduationCap, color: 'text-purple-600' },
    { value: 'course', label: 'Hoàn thành môn học', icon: BookOpen, color: 'text-blue-600' },
    { value: 'credit', label: 'Tích lũy tín chỉ', icon: Star, color: 'text-orange-600' },
    { value: 'skill', label: 'Phát triển kỹ năng', icon: Briefcase, color: 'text-cyan-600' },
    { value: 'custom', label: 'Mục tiêu khác', icon: Target, color: 'text-slate-600' },
];

const STATUS_LABELS: Record<string, { label: string; className: string }> = {
    active: { label: 'Đang theo dõi', className: 'bg-emerald-100 text-emerald-700' },
    paused: { label: 'Tạm dừng', className: 'bg-amber-100 text-amber-700' },
    completed: { label: 'Hoàn thành', className: 'bg-blue-100 text-blue-700' },
    failed: { label: 'Thất bại', className: 'bg-red-100 text-red-700' },
    cancelled: { label: 'Đã huỷ', className: 'bg-slate-100 text-slate-700' },
};

// ─── Helpers ──────────────────────────────────────────────
function getTypeInfo(type: GoalType) {
    return GOAL_TYPE_OPTIONS.find(o => o.value === type) ?? GOAL_TYPE_OPTIONS[GOAL_TYPE_OPTIONS.length - 1];
}

function getProgressColor(progress: number, isGpaBelowTarget: boolean) {
    if (isGpaBelowTarget) return 'bg-red-500';
    if (progress >= 80) return 'bg-emerald-500';
    if (progress >= 50) return 'bg-amber-500';
    return 'bg-blue-500';
}

function formatDeadline(deadline?: string) {
    if (!deadline) return null;
    const d = new Date(deadline);
    const now = new Date();
    const diff = Math.ceil((d.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));
    if (diff < 0) return { text: 'Đã quá hạn', urgent: true };
    if (diff === 0) return { text: 'Hôm nay', urgent: true };
    if (diff <= 7) return { text: `Còn ${diff} ngày`, urgent: true };
    if (diff <= 30) return { text: `Còn ${diff} ngày`, urgent: false };
    return { text: d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' }), urgent: false };
}

// ─── Goal Card Component ──────────────────────────────────
function GoalCard({
    goal,
    gpa4,
    onEdit,
    onDelete,
    onComplete,
}: {
    goal: Goal;
    gpa4: number | null;
    onEdit: () => void;
    onDelete: () => void;
    onComplete: () => void;
}) {
    const info = getTypeInfo(goal.type);
    const Icon = info.icon;
    const statusInfo = STATUS_LABELS[goal.status] ?? { label: goal.status, className: 'bg-slate-100 text-slate-700' };
    const dl = formatDeadline(goal.deadline);

    // For GPA goals, compute real progress using actual GPA
    let displayProgress = goal.progress;
    let isGpaBelowTarget = false;
    let gpaTargetValue: number | null = null;
    let gpaHint: string | null = null;

    if (goal.type === 'gpa_target' && goal.targetValue?.gpa) {
        gpaTargetValue = goal.targetValue.gpa;
        if (gpa4 !== null) {
            displayProgress = Math.min(100, (gpa4 / gpaTargetValue) * 100);
            isGpaBelowTarget = gpa4 < gpaTargetValue;
            gpaHint = `GPA hiện tại: ${gpa4.toFixed(2)} / Mục tiêu: ${gpaTargetValue.toFixed(2)}`;
        }
    } else if (goal.type === 'credit' && goal.targetValue?.credits) {
        const target = goal.targetValue.credits;
        const current = goal.currentValue?.credits ?? 0;
        displayProgress = Math.min(100, (current / target) * 100);
        gpaHint = `${current} / ${target} tín chỉ`;
    }

    return (
        <Card className="hover:shadow-md transition-all group">
            <CardContent className="p-5">
                {/* Header */}
                <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-3 flex-1 min-w-0">
                        <div className={`h-10 w-10 rounded-xl flex items-center justify-center bg-slate-100 shrink-0`}>
                            <Icon className={`h-5 w-5 ${info.color}`} />
                        </div>
                        <div className="min-w-0">
                            <h4 className="text-sm font-semibold text-slate-900 truncate">{goal.title}</h4>
                            <Badge variant="outline" className={`text-[10px] mt-1 ${statusInfo.className}`}>
                                {statusInfo.label}
                            </Badge>
                        </div>
                    </div>
                    {/* Action buttons */}
                    {goal.status === 'active' && (
                        <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity shrink-0 ml-2">
                            <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onEdit}>
                                <Pencil className="h-3.5 w-3.5" />
                            </Button>
                            <Button variant="ghost" size="icon" className="h-7 w-7 text-emerald-600" onClick={onComplete}>
                                <CheckCircle2 className="h-3.5 w-3.5" />
                            </Button>
                            <Button variant="ghost" size="icon" className="h-7 w-7 text-red-500" onClick={onDelete}>
                                <Trash2 className="h-3.5 w-3.5" />
                            </Button>
                        </div>
                    )}
                </div>

                {/* Progress */}
                <div className="space-y-1.5 mb-3">
                    <div className="flex justify-between items-center">
                        <span className="text-xs text-slate-500">Tiến độ</span>
                        <span className="text-sm font-bold text-slate-800">{Math.round(displayProgress)}%</span>
                    </div>
                    <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                        <div
                            className={`h-full rounded-full transition-all ${getProgressColor(displayProgress, isGpaBelowTarget)}`}
                            style={{ width: `${displayProgress}%` }}
                        />
                    </div>
                    {gpaHint && (
                        <p className={`text-[11px] ${isGpaBelowTarget ? 'text-red-500 font-medium' : 'text-slate-500'}`}>
                            {isGpaBelowTarget && <AlertTriangle className="inline h-3 w-3 mr-1" />}
                            {gpaHint}
                        </p>
                    )}
                </div>

                {/* Footer */}
                <div className="flex items-center justify-between">
                    {dl ? (
                        <span className={`flex items-center gap-1 text-[11px] ${dl.urgent ? 'text-red-500 font-medium' : 'text-slate-400'}`}>
                            <Clock className="h-3 w-3" />
                            {dl.text}
                        </span>
                    ) : (
                        <span className="text-[11px] text-slate-400">Không có deadline</span>
                    )}
                    {goal.priority !== undefined && goal.priority > 0 && (
                        <span className="flex items-center gap-0.5 text-[11px] text-amber-500">
                            <Flag className="h-3 w-3" />
                            Ưu tiên
                        </span>
                    )}
                </div>
            </CardContent>
        </Card>
    );
}

// ─── Create / Edit Dialog ─────────────────────────────────
interface GoalFormData {
    title: string;
    description: string;
    type: GoalType;
    targetGpa: string;
    targetCredits: string;
    deadline: string;
    priority: boolean;
}

function GoalFormDialog({
    open,
    editGoal,
    onClose,
    onSave,
}: {
    open: boolean;
    editGoal: Goal | null;
    onClose: () => void;
    onSave: (data: GoalFormData) => Promise<void>;
}) {
    const [saving, setSaving] = useState(false);
    const [form, setForm] = useState<GoalFormData>({
        title: '',
        description: '',
        type: 'gpa_target',
        targetGpa: '',
        targetCredits: '',
        deadline: '',
        priority: false,
    });

    useEffect(() => {
        if (editGoal) {
            setForm({
                title: editGoal.title,
                description: '',
                type: editGoal.type,
                targetGpa: editGoal.targetValue?.gpa?.toString() ?? '',
                targetCredits: editGoal.targetValue?.credits?.toString() ?? '',
                deadline: editGoal.deadline ? editGoal.deadline.slice(0, 10) : '',
                priority: (editGoal.priority ?? 0) > 0,
            });
        } else {
            setForm({ title: '', description: '', type: 'gpa_target', targetGpa: '', targetCredits: '', deadline: '', priority: false });
        }
    }, [editGoal, open]);

    const handleSubmit = async () => {
        if (!form.title.trim()) { toast.error('Vui lòng nhập tên mục tiêu'); return; }
        setSaving(true);
        try {
            await onSave(form);
        } finally {
            setSaving(false);
        }
    };

    return (
        <Dialog open={open} onOpenChange={v => !v && onClose()}>
            <DialogContent className="max-w-md">
                <DialogHeader>
                    <DialogTitle>{editGoal ? 'Chỉnh sửa mục tiêu' : 'Tạo mục tiêu học tập'}</DialogTitle>
                </DialogHeader>
                <div className="space-y-4 py-2">
                    <div className="space-y-1.5">
                        <Label>Loại mục tiêu</Label>
                        <Select value={form.type} onValueChange={v => setForm(f => ({ ...f, type: v as GoalType }))}>
                            <SelectTrigger>
                                <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                                {GOAL_TYPE_OPTIONS.map(o => (
                                    <SelectItem key={o.value} value={o.value}>
                                        <span className="flex items-center gap-2">
                                            <o.icon className={`h-4 w-4 ${o.color}`} />
                                            {o.label}
                                        </span>
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="space-y-1.5">
                        <Label>Tên mục tiêu <span className="text-red-500">*</span></Label>
                        <Input
                            placeholder="VD: Đạt GPA 3.5 học kỳ này"
                            value={form.title}
                            onChange={e => setForm(f => ({ ...f, title: e.target.value }))}
                        />
                    </div>

                    <div className="space-y-1.5">
                        <Label>Mô tả (tuỳ chọn)</Label>
                        <Textarea
                            placeholder="Ghi chú thêm về mục tiêu..."
                            value={form.description}
                            onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                            rows={2}
                        />
                    </div>

                    {form.type === 'gpa_target' && (
                        <div className="space-y-1.5">
                            <Label>GPA mục tiêu (thang 4)</Label>
                            <Input
                                type="number"
                                min={0}
                                max={4}
                                step={0.1}
                                placeholder="VD: 3.5"
                                value={form.targetGpa}
                                onChange={e => setForm(f => ({ ...f, targetGpa: e.target.value }))}
                            />
                        </div>
                    )}

                    {(form.type === 'credit' as string) === form.type && (
                        <div className="space-y-1.5">
                            <Label>Số tín chỉ mục tiêu</Label>
                            <Input
                                type="number"
                                min={1}
                                placeholder="VD: 120"
                                value={form.targetCredits}
                                onChange={e => setForm(f => ({ ...f, targetCredits: e.target.value }))}
                            />
                        </div>
                    )}

                    <div className="space-y-1.5">
                        <Label>Deadline</Label>
                        <Input
                            type="date"
                            value={form.deadline}
                            onChange={e => setForm(f => ({ ...f, deadline: e.target.value }))}
                        />
                    </div>

                    <div className="flex items-center gap-2">
                        <input
                            type="checkbox"
                            id="priority"
                            checked={form.priority}
                            onChange={e => setForm(f => ({ ...f, priority: e.target.checked }))}
                            className="h-4 w-4 rounded border-slate-300"
                        />
                        <Label htmlFor="priority" className="cursor-pointer">Đánh dấu ưu tiên</Label>
                    </div>
                </div>
                <DialogFooter>
                    <Button variant="outline" onClick={onClose} disabled={saving}>Huỷ</Button>
                    <Button onClick={handleSubmit} disabled={saving}>
                        {saving ? <RefreshCw className="h-4 w-4 animate-spin mr-2" /> : null}
                        {editGoal ? 'Lưu thay đổi' : 'Tạo mục tiêu'}
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    );
}

// ─── Main Page ────────────────────────────────────────────
export default function StudentGoals() {
    const [goals, setGoals] = useState<Goal[]>([]);
    const [loading, setLoading] = useState(true);
    const [gpa4, setGpa4] = useState<number | null>(null);
    const [totalCredits, setTotalCredits] = useState<number>(0);
    const [requiredCredits, setRequiredCredits] = useState<number>(0);
    const [dialogOpen, setDialogOpen] = useState(false);
    const [editGoal, setEditGoal] = useState<Goal | null>(null);
    const [deleteTarget, setDeleteTarget] = useState<Goal | null>(null);

    const fetchData = async () => {
        setLoading(true);
        const [goalsResult, dashboardResult] = await Promise.allSettled([
            agentService.getGoals(),
            studentService.getDashboard(),
        ]);

        if (goalsResult.status === 'fulfilled') {
            setGoals(goalsResult.value);
        } else {
            setGoals([]);
            toast.error('Không thể tải danh sách mục tiêu');
            console.error('Failed to load goals', goalsResult.reason);
        }

        if (dashboardResult.status === 'fulfilled') {
            setGpa4(dashboardResult.value.gpa_4);
            setTotalCredits(dashboardResult.value.total_credits_earned);
            setRequiredCredits(dashboardResult.value.total_credits_required);
        } else {
            setGpa4(null);
            setTotalCredits(0);
            setRequiredCredits(0);
            console.warn('Failed to load dashboard for goals page', dashboardResult.reason);
        }

        setLoading(false);
    };

    useEffect(() => { fetchData(); }, []);

    // Auto-update credit goals progress based on actual credits
    useEffect(() => {
        if (!totalCredits || !goals.length) return;
        goals.forEach(async (g) => {
            if (g.type === 'credit' && g.targetValue?.credits && g.status === 'active') {
                const realProgress = Math.min(100, (totalCredits / g.targetValue.credits) * 100);
                if (Math.abs(realProgress - g.progress) > 1) {
                    try {
                        await agentService.updateGoal(g.id, { ...g, progress: realProgress, currentValue: { credits: totalCredits } });
                    } catch { /* silent */ }
                }
            }
        });
    }, [goals, totalCredits]);

    const handleSave = async (form: GoalFormData) => {
        const targetValue: Record<string, number> = {};
        if (form.type === 'gpa_target' && form.targetGpa) targetValue.gpa = parseFloat(form.targetGpa);
        if (form.type === 'credit' && form.targetCredits) targetValue.credits = parseInt(form.targetCredits);

        const payload: Partial<Goal> = {
            title: form.title.trim(),
            type: form.type,
            targetValue: Object.keys(targetValue).length ? targetValue : undefined,
            deadline: form.deadline ? new Date(form.deadline).toISOString() : undefined,
            priority: form.priority ? 1 : 0,
        };

        try {
            if (editGoal) {
                const updated = await agentService.updateGoal(editGoal.id, payload);
                setGoals(gs => gs.map(g => g.id === updated.id ? updated : g));
                toast.success('Đã cập nhật mục tiêu');
            } else {
                const created = await agentService.createGoal(payload);
                setGoals(gs => [created, ...gs]);
                toast.success('Đã tạo mục tiêu mới');
            }
            setDialogOpen(false);
            setEditGoal(null);
        } catch {
            toast.error('Có lỗi xảy ra, vui lòng thử lại');
            throw new Error('save failed');
        }
    };

    const handleComplete = async (goal: Goal) => {
        try {
            const updated = await agentService.updateGoal(goal.id, { ...goal, status: 'completed' as Goal['status'], progress: 100 });
            setGoals(gs => gs.map(g => g.id === updated.id ? updated : g));
            toast.success('Đã đánh dấu hoàn thành!');
        } catch {
            toast.error('Có lỗi xảy ra');
        }
    };

    const handleDelete = async () => {
        if (!deleteTarget) return;
        try {
            await agentService.deleteGoal(deleteTarget.id);
            setGoals(gs => gs.filter(g => g.id !== deleteTarget.id));
            toast.success('Đã xoá mục tiêu');
        } catch {
            toast.error('Có lỗi xảy ra');
        } finally {
            setDeleteTarget(null);
        }
    };

    const activeGoals = goals.filter(g => g.status === 'active');
    const completedGoals = goals.filter(g => g.status === 'completed');
    const gpaGoals = activeGoals.filter(g => g.type === 'gpa_target');
    const belowTargetGoals = gpaGoals.filter(g => gpa4 !== null && g.targetValue?.gpa && gpa4 < g.targetValue.gpa);
    const avgProgress = activeGoals.length ? activeGoals.reduce((s, g) => s + g.progress, 0) / activeGoals.length : 0;
    const creditProgress = requiredCredits ? Math.round((totalCredits / requiredCredits) * 100) : 0;

    return (
        <AppLayout>
            <div className="max-w-5xl mx-auto space-y-6">
                {/* Header */}
                <div className="flex items-center justify-between">
                    <div>
                        <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
                            <Target className="h-6 w-6 text-primary" />
                            Mục tiêu học tập
                        </h1>
                        <p className="text-sm text-slate-500 mt-0.5">Đặt và theo dõi mục tiêu học tập của bạn</p>
                    </div>
                    <Button onClick={() => { setEditGoal(null); setDialogOpen(true); }} className="gap-2">
                        <Plus className="h-4 w-4" />
                        Thêm mục tiêu
                    </Button>
                </div>

                {/* Stats row */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <Card>
                        <CardContent className="p-4 flex items-center gap-3">
                            <div className="h-10 w-10 rounded-xl bg-emerald-50 flex items-center justify-center">
                                <TrendingUp className="h-5 w-5 text-emerald-600" />
                            </div>
                            <div>
                                <p className="text-xl font-bold">{gpa4?.toFixed(2) ?? '—'}</p>
                                <p className="text-xs text-slate-500">GPA hiện tại (4)</p>
                            </div>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardContent className="p-4 flex items-center gap-3">
                            <div className="h-10 w-10 rounded-xl bg-blue-50 flex items-center justify-center">
                                <Target className="h-5 w-5 text-blue-600" />
                            </div>
                            <div>
                                <p className="text-xl font-bold">{activeGoals.length}</p>
                                <p className="text-xs text-slate-500">Mục tiêu đang theo dõi</p>
                            </div>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardContent className="p-4 flex items-center gap-3">
                            <div className="h-10 w-10 rounded-xl bg-amber-50 flex items-center justify-center">
                                <BarChart3 className="h-5 w-5 text-amber-600" />
                            </div>
                            <div>
                                <p className="text-xl font-bold">{Math.round(avgProgress)}%</p>
                                <p className="text-xs text-slate-500">Tiến độ trung bình</p>
                            </div>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardContent className="p-4 flex items-center gap-3">
                            <div className="h-10 w-10 rounded-xl bg-purple-50 flex items-center justify-center">
                                <Trophy className="h-5 w-5 text-purple-600" />
                            </div>
                            <div>
                                <p className="text-xl font-bold">{completedGoals.length}</p>
                                <p className="text-xs text-slate-500">Đã hoàn thành</p>
                            </div>
                        </CardContent>
                    </Card>
                </div>

                {/* Credit progress bar */}
                {requiredCredits > 0 && (
                    <Card>
                        <CardContent className="p-4">
                            <div className="flex items-center justify-between mb-2">
                                <div className="flex items-center gap-2">
                                    <GraduationCap className="h-4 w-4 text-purple-600" />
                                    <span className="text-sm font-medium">Tiến độ tích lũy tín chỉ</span>
                                </div>
                                <span className="text-sm font-bold text-slate-700">{totalCredits}/{requiredCredits} tín chỉ ({creditProgress}%)</span>
                            </div>
                            <Progress value={creditProgress} className="h-3" />
                            <p className="text-xs text-slate-400 mt-1.5">Còn {requiredCredits - totalCredits} tín chỉ để hoàn thành chương trình học</p>
                        </CardContent>
                    </Card>
                )}

                {/* Warning banner for GPA goals below target */}
                {belowTargetGoals.length > 0 && (
                    <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-start gap-3">
                        <AlertTriangle className="h-5 w-5 text-red-500 shrink-0 mt-0.5" />
                        <div>
                            <p className="text-sm font-semibold text-red-700">GPA chưa đạt mục tiêu</p>
                            <p className="text-xs text-red-600 mt-0.5">
                                GPA hiện tại của bạn ({gpa4?.toFixed(2)}) thấp hơn{' '}
                                {belowTargetGoals.map(g => `"${g.title}" (${g.targetValue?.gpa})`).join(', ')}.
                                Hãy cố gắng hơn trong các môn học tiếp theo!
                            </p>
                        </div>
                    </div>
                )}

                {/* Goals tabs */}
                <Tabs defaultValue="active">
                    <TabsList>
                        <TabsTrigger value="active">
                            Đang theo dõi
                            {activeGoals.length > 0 && (
                                <Badge variant="secondary" className="ml-1.5 text-[10px] h-4 px-1">{activeGoals.length}</Badge>
                            )}
                        </TabsTrigger>
                        <TabsTrigger value="completed">
                            Đã hoàn thành
                            {completedGoals.length > 0 && (
                                <Badge variant="secondary" className="ml-1.5 text-[10px] h-4 px-1">{completedGoals.length}</Badge>
                            )}
                        </TabsTrigger>
                    </TabsList>

                    <TabsContent value="active" className="mt-4">
                        {loading ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {[1, 2, 3].map(i => (
                                    <Card key={i} className="animate-pulse">
                                        <CardContent className="p-5 h-32 bg-slate-50" />
                                    </Card>
                                ))}
                            </div>
                        ) : activeGoals.length === 0 ? (
                            <Card>
                                <CardContent className="p-12 text-center">
                                    <Target className="h-12 w-12 text-slate-300 mx-auto mb-3" />
                                    <p className="text-slate-500 font-medium">Chưa có mục tiêu nào</p>
                                    <p className="text-sm text-slate-400 mt-1 mb-4">Hãy đặt mục tiêu đầu tiên của bạn!</p>
                                    <Button onClick={() => { setEditGoal(null); setDialogOpen(true); }} variant="outline" className="gap-2">
                                        <Plus className="h-4 w-4" />
                                        Tạo mục tiêu
                                    </Button>
                                </CardContent>
                            </Card>
                        ) : (
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {activeGoals.map(goal => (
                                    <GoalCard
                                        key={goal.id}
                                        goal={goal}
                                        gpa4={gpa4}
                                        onEdit={() => { setEditGoal(goal); setDialogOpen(true); }}
                                        onDelete={() => setDeleteTarget(goal)}
                                        onComplete={() => handleComplete(goal)}
                                    />
                                ))}
                            </div>
                        )}
                    </TabsContent>

                    <TabsContent value="completed" className="mt-4">
                        {completedGoals.length === 0 ? (
                            <Card>
                                <CardContent className="p-12 text-center">
                                    <Trophy className="h-12 w-12 text-slate-300 mx-auto mb-3" />
                                    <p className="text-slate-500">Chưa có mục tiêu nào được hoàn thành</p>
                                </CardContent>
                            </Card>
                        ) : (
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {completedGoals.map(goal => (
                                    <GoalCard
                                        key={goal.id}
                                        goal={goal}
                                        gpa4={gpa4}
                                        onEdit={() => {}}
                                        onDelete={() => {}}
                                        onComplete={() => {}}
                                    />
                                ))}
                            </div>
                        )}
                    </TabsContent>
                </Tabs>
            </div>

            {/* Form dialog */}
            <GoalFormDialog
                open={dialogOpen}
                editGoal={editGoal}
                onClose={() => { setDialogOpen(false); setEditGoal(null); }}
                onSave={handleSave}
            />

            {/* Delete confirm */}
            <AlertDialog open={!!deleteTarget} onOpenChange={v => !v && setDeleteTarget(null)}>
                <AlertDialogContent>
                    <AlertDialogHeader>
                        <AlertDialogTitle>Xoá mục tiêu?</AlertDialogTitle>
                        <AlertDialogDescription>
                            Bạn chắc chắn muốn xoá mục tiêu "<strong>{deleteTarget?.title}</strong>"? Hành động này không thể hoàn tác.
                        </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                        <AlertDialogCancel>Huỷ</AlertDialogCancel>
                        <AlertDialogAction className="bg-red-500 hover:bg-red-600" onClick={handleDelete}>Xoá</AlertDialogAction>
                    </AlertDialogFooter>
                </AlertDialogContent>
            </AlertDialog>
        </AppLayout>
    );
}
