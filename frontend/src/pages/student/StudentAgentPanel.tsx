import { AppLayout } from '@/components/layout/AppLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
    Target, Shield, History, Brain,
    Plus, RefreshCw, ChevronRight, Sparkles, TrendingUp,
    Calendar, AlertTriangle, CheckCircle2, Clock, Pencil, Settings, Trash2,
    GraduationCap, Lightbulb, Briefcase, BookOpen, Star, Bot, Cpu, User
} from 'lucide-react';
import { useState, useEffect, useCallback } from 'react';
import { agentService } from '@/services/agent.service';
import { toast } from 'sonner';
import type { Goal } from '@/components/agent/GoalChips';
import {
    ApprovalQueue,
    AuditLogViewer,
    MemoryDrawer,
    RuleBuilder,
    type ApprovalItem,
    type AuditLogEntry,
    type AgentMemoryItem,
    type AutomationRule,
} from '@/components/agent';
import { GoalDialog } from '@/components/agent/GoalDialog';

// ─────────────────────────────────────────────────────────
// Stat Card
// ─────────────────────────────────────────────────────────
function StatCard({
    icon: Icon,
    label,
    value,
    subtext,
    color,
}: {
    icon: typeof Target;
    label: string;
    value: string | number;
    subtext?: string;
    color: string;
}) {
    return (
        <Card className="relative overflow-hidden">
            <div className={`absolute inset-0 ${color} opacity-5`} />
            <CardContent className="p-4 flex items-center gap-4">
                <div className={`h-12 w-12 rounded-xl flex items-center justify-center ${color} bg-opacity-15`}>
                    <Icon className="h-6 w-6 text-white" />
                </div>
                <div>
                    <p className="text-2xl font-bold text-slate-900">{value}</p>
                    <p className="text-xs text-slate-500">{label}</p>
                    {subtext && <p className="text-[10px] text-slate-400 mt-0.5">{subtext}</p>}
                </div>
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────────────────
// Goal Card Component
// ─────────────────────────────────────────────────────────
function GoalCard({
    goal,
    onEdit,
    onDelete,
}: {
    goal: Goal;
    onEdit: () => void;
    onDelete: () => void;
}) {
    const statusColors: Record<string, string> = {
        active: 'bg-emerald-100 text-emerald-700',
        paused: 'bg-amber-100 text-amber-700',
        completed: 'bg-blue-100 text-blue-700',
    };
    const typeIcons: Record<string, typeof Target> = {
        gpa_target: Target,
        graduation: GraduationCap,
        skill: Lightbulb,
        career: Briefcase,
        course: BookOpen,
        custom: Star,
    };
    const GoalTypeIcon = typeIcons[goal.type] || Star;

    return (
        <Card className="hover:shadow-md transition-shadow group">
            <CardContent className="p-4">
                <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-2">
                        <div className="h-8 w-8 rounded-lg bg-primary/10 flex items-center justify-center">
                            <GoalTypeIcon className="h-4 w-4 text-primary" />
                        </div>
                        <div>
                            <h4 className="text-sm font-semibold text-slate-900">{goal.title}</h4>
                            <Badge variant="outline" className={`text-[10px] mt-1 ${statusColors[goal.status] || ''}`}>
                                {goal.status}
                            </Badge>
                        </div>
                    </div>
                    <div className="flex gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
                        <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7"
                            onClick={onEdit}
                            title="Chỉnh sửa"
                        >
                            <Pencil className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7 text-red-400 hover:text-red-600 hover:bg-red-50"
                            onClick={onDelete}
                            title="Xóa mục tiêu"
                        >
                            <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                    </div>
                </div>
                <div className="mt-2">
                    <div className="flex items-center justify-between text-xs text-slate-500 mb-1.5">
                        <span>Tiến độ</span>
                        <span className="font-semibold text-slate-700">{goal.progress}%</span>
                    </div>
                    <div className="h-2 w-full bg-slate-100 rounded-full overflow-hidden">
                        <div
                            className="h-full rounded-full transition-all duration-500 bg-gradient-to-r from-primary to-primary/70"
                            style={{ width: `${Math.min(goal.progress, 100)}%` }}
                        />
                    </div>
                </div>
                {goal.deadline && (
                    <div className="mt-2 flex items-center gap-1.5 text-xs text-slate-400">
                        <Calendar className="h-3 w-3" />
                        <span>Hạn: {new Date(goal.deadline).toLocaleDateString('vi-VN')}</span>
                    </div>
                )}
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────────────────
// Main Page Component
// ─────────────────────────────────────────────────────────
export default function StudentAgentPanel() {
    const [activeTab, setActiveTab] = useState('overview');
    const [goals, setGoals] = useState<Goal[]>([]);
    const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
    const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
    const [memories, setMemories] = useState<AgentMemoryItem[]>([]);
    const [rules, setRules] = useState<AutomationRule[]>([]);
    const [isLoading, setIsLoading] = useState(true);

    // Goal dialog
    const [isGoalDialogOpen, setIsGoalDialogOpen] = useState(false);
    const [editingGoal, setEditingGoal] = useState<Goal | undefined>(undefined);

    // Memory drawer
    const [showMemory, setShowMemory] = useState(false);

    const fetchAll = useCallback(async () => {
        setIsLoading(true);
        try {
            const [goalsData, approvalsData, auditData, memoryData, rulesData] = await Promise.allSettled([
                agentService.getGoals(),
                agentService.getPendingActions(),
                agentService.getAuditLogs(50),
                agentService.getMemories(),
                agentService.getRules(),
            ]);
            if (goalsData.status === 'fulfilled') setGoals(goalsData.value);
            if (approvalsData.status === 'fulfilled') setApprovals(approvalsData.value);
            if (auditData.status === 'fulfilled') setAuditLogs(auditData.value);
            if (memoryData.status === 'fulfilled') setMemories(memoryData.value);
            if (rulesData.status === 'fulfilled') setRules(rulesData.value);
        } catch (e) {
            console.error('Failed to fetch agent data', e);
        } finally {
            setIsLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchAll();
    }, [fetchAll]);

    const handleSaveGoal = async (data: Partial<Goal>) => {
        try {
            if (editingGoal) {
                await agentService.updateGoal(editingGoal.id, data);
                toast.success('Đã cập nhật mục tiêu');
            } else {
                await agentService.createGoal(data);
                toast.success('Đã tạo mục tiêu mới');
            }
            fetchAll();
            setIsGoalDialogOpen(false);
            setEditingGoal(undefined);
        } catch (error) {
            console.error('Failed to save goal', error);
            toast.error('Có lỗi xảy ra khi lưu mục tiêu');
        }
    };

    const handleDeleteGoal = async (id: number | string) => {
        if (!confirm('Xóa mục tiêu này?')) return;
        try {
            await agentService.deleteGoal(id);
            toast.success('Đã xóa mục tiêu');
            fetchAll();
        } catch {
            toast.error('Không thể xóa mục tiêu');
        }
    };

    const activeGoals = goals.filter(g => g.status === 'active');
    const completedGoals = goals.filter(g => g.status === 'completed');
    const avgProgress = activeGoals.length > 0
        ? Math.round(activeGoals.reduce((sum, g) => sum + g.progress, 0) / activeGoals.length)
        : 0;

    return (
        <AppLayout title="Agent Panel">
          <div className="space-y-6">
            {/* Quick Actions */}
            <div className="flex justify-end gap-2">
                <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setShowMemory(true)}
                    className="gap-1.5"
                >
                    <Brain className="h-4 w-4" />
                    Bộ nhớ
                </Button>
                <Button
                    variant="outline"
                    size="sm"
                    onClick={fetchAll}
                    className="gap-1.5"
                >
                    <RefreshCw className="h-4 w-4" />
                    Làm mới
                </Button>
            </div>

            {/* Stats Row */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <StatCard
                        icon={Target}
                        label="Mục tiêu đang hoạt động"
                        value={activeGoals.length}
                        subtext={`${completedGoals.length} hoàn thành`}
                        color="bg-emerald-500"
                    />
                    <StatCard
                        icon={TrendingUp}
                        label="Tiến độ trung bình"
                        value={`${avgProgress}%`}
                        color="bg-blue-500"
                    />
                    <StatCard
                        icon={Shield}
                        label="Chờ duyệt"
                        value={approvals.length}
                        subtext={approvals.length > 0 ? 'Cần xử lý' : 'Không có'}
                        color="bg-amber-500"
                    />
                    <StatCard
                        icon={History}
                        label="Hoạt động gần đây"
                        value={auditLogs.length}
                        subtext="entries"
                        color="bg-violet-500"
                    />
                </div>

                {/* Main Tabs */}
                <Tabs value={activeTab} onValueChange={setActiveTab}>
                    <TabsList className="bg-white border shadow-sm mb-4">
                        <TabsTrigger value="overview" className="gap-1.5">
                            <Sparkles className="h-3.5 w-3.5" />
                            Tổng quan
                        </TabsTrigger>
                        <TabsTrigger value="goals" className="gap-1.5">
                            <Target className="h-3.5 w-3.5" />
                            Mục tiêu ({goals.length})
                        </TabsTrigger>
                        <TabsTrigger value="approvals" className="gap-1.5">
                            <Shield className="h-3.5 w-3.5" />
                            Phê duyệt
                            {approvals.length > 0 && (
                                <Badge variant="destructive" className="ml-1 h-4 px-1 text-[10px]">
                                    {approvals.length}
                                </Badge>
                            )}
                        </TabsTrigger>
                        <TabsTrigger value="audit" className="gap-1.5">
                            <History className="h-3.5 w-3.5" />
                            Nhật ký
                        </TabsTrigger>
                        <TabsTrigger value="rules" className="gap-1.5">
                            <Settings className="h-3.5 w-3.5" />
                            Tự động ({rules.length})
                        </TabsTrigger>
                    </TabsList>

                    {/* Overview Tab */}
                    <TabsContent value="overview" className="space-y-6">
                        {/* Active Goals */}
                        <Card>
                            <CardHeader className="pb-3">
                                <div className="flex items-center justify-between">
                                    <CardTitle className="text-base flex items-center gap-2">
                                        <Target className="h-4 w-4 text-emerald-500" />
                                        Mục tiêu hiện tại
                                    </CardTitle>
                                    <Button
                                        size="sm"
                                        variant="ghost"
                                        className="gap-1.5 text-xs"
                                        onClick={() => {
                                            setEditingGoal(undefined);
                                            setIsGoalDialogOpen(true);
                                        }}
                                    >
                                        <Plus className="h-3.5 w-3.5" /> Thêm
                                    </Button>
                                </div>
                            </CardHeader>
                            <CardContent>
                                {activeGoals.length === 0 ? (
                                    <div className="text-center py-8 text-slate-400">
                                        <Target className="h-10 w-10 mx-auto mb-2 opacity-30" />
                                        <p className="text-sm">Chưa có mục tiêu nào</p>
                                        <Button
                                            variant="outline"
                                            size="sm"
                                            className="mt-3"
                                            onClick={() => {
                                                setEditingGoal(undefined);
                                                setIsGoalDialogOpen(true);
                                            }}
                                        >
                                            <Plus className="h-3.5 w-3.5 mr-1" /> Tạo mục tiêu đầu tiên
                                        </Button>
                                    </div>
                                ) : (
                                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                                        {activeGoals.map((goal) => (
                                            <GoalCard
                                                key={goal.id}
                                                goal={goal}
                                                onEdit={() => {
                                                    setEditingGoal(goal);
                                                    setIsGoalDialogOpen(true);
                                                }}
                                                onDelete={() => handleDeleteGoal(goal.id)}
                                            />
                                        ))}
                                    </div>
                                )}
                            </CardContent>
                        </Card>

                        {/* Pending Approvals */}
                        {approvals.length > 0 && (
                            <Card className="border-amber-200">
                                <CardHeader className="pb-3">
                                    <CardTitle className="text-base flex items-center gap-2">
                                        <AlertTriangle className="h-4 w-4 text-amber-500" />
                                        Cần phê duyệt ({approvals.length})
                                    </CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <div className="space-y-2">
                                        {approvals.slice(0, 5).map((item) => (
                                            <div
                                                key={item.id}
                                                className="flex items-center justify-between p-3 rounded-lg bg-amber-50/50 border border-amber-100"
                                            >
                                                <div className="flex items-center gap-3">
                                                    <Shield className="h-4 w-4 text-amber-500" />
                                                    <div>
                                                        <p className="text-sm font-medium text-slate-900">{item.title}</p>
                                                        <p className="text-xs text-slate-500">{item.description}</p>
                                                    </div>
                                                </div>
                                                <div className="flex gap-1.5">
                                                    <Button
                                                        size="sm"
                                                        variant="outline"
                                                        className="h-7 text-xs text-emerald-600 hover:bg-emerald-50"
                                                        onClick={async () => {
                                                            try {
                                                                await agentService.approveAction(item.id);
                                                                toast.success('Đã duyệt');
                                                                fetchAll();
                                                            } catch { toast.error('Lỗi'); }
                                                        }}
                                                    >
                                                        <CheckCircle2 className="h-3 w-3 mr-1" /> Duyệt
                                                    </Button>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </CardContent>
                            </Card>
                        )}

                        {/* Recent Activity */}
                        <Card>
                            <CardHeader className="pb-3">
                                <div className="flex items-center justify-between">
                                    <CardTitle className="text-base flex items-center gap-2">
                                        <Clock className="h-4 w-4 text-violet-500" />
                                        Hoạt động gần đây
                                    </CardTitle>
                                    <Button
                                        size="sm"
                                        variant="ghost"
                                        className="gap-1 text-xs"
                                        onClick={() => setActiveTab('audit')}
                                    >
                                        Xem tất cả <ChevronRight className="h-3 w-3" />
                                    </Button>
                                </div>
                            </CardHeader>
                            <CardContent>
                                <div className="space-y-2">
                                    {auditLogs.slice(0, 5).map((log) => {
                                        const ActorIcon = log.actorType === 'agent' ? Bot : log.actorType === 'system' ? Cpu : User;
                                        return (
                                            <div
                                                key={log.id}
                                                className="flex items-center gap-3 p-2.5 rounded-lg hover:bg-slate-50 transition-colors"
                                            >
                                                <div className={`h-8 w-8 rounded-full flex items-center justify-center text-xs font-bold ${log.actorType === 'agent' ? 'bg-violet-100 text-violet-600' :
                                                    log.actorType === 'system' ? 'bg-slate-100 text-slate-600' :
                                                        'bg-blue-100 text-blue-600'
                                                    }`}>
                                                    <ActorIcon className="h-4 w-4" />
                                                </div>
                                                <div className="flex-1 min-w-0">
                                                    <p className="text-sm text-slate-700 truncate">{log.actionDescription}</p>
                                                    <p className="text-[10px] text-slate-400">{log.entityType} #{log.entityId}</p>
                                                </div>
                                                <p className="text-[10px] text-slate-400 shrink-0">
                                                    {log.createdAt ? new Date(log.createdAt).toLocaleString('vi-VN', {
                                                        hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit'
                                                    }) : ''}
                                                </p>
                                            </div>
                                        );
                                    })}
                                    {auditLogs.length === 0 && (
                                        <p className="text-center text-sm text-slate-400 py-6">Chưa có hoạt động nào</p>
                                    )}
                                </div>
                            </CardContent>
                        </Card>
                    </TabsContent>

                    {/* Goals Tab */}
                    <TabsContent value="goals" className="space-y-4">
                        <div className="flex items-center justify-between">
                            <h2 className="text-base font-semibold text-slate-900">
                                Tất cả mục tiêu ({goals.length})
                            </h2>
                            <Button
                                size="sm"
                                className="gap-1.5"
                                onClick={() => {
                                    setEditingGoal(undefined);
                                    setIsGoalDialogOpen(true);
                                }}
                            >
                                <Plus className="h-3.5 w-3.5" /> Thêm mục tiêu
                            </Button>
                        </div>
                        {goals.length === 0 ? (
                            <Card>
                                <CardContent className="py-12 text-center">
                                    <Target className="h-12 w-12 mx-auto mb-3 text-slate-300" />
                                    <p className="text-slate-500">Chưa có mục tiêu nào</p>
                                    <p className="text-xs text-slate-400 mt-1">Thêm mục tiêu để Agent hỗ trợ bạn tốt hơn</p>
                                </CardContent>
                            </Card>
                        ) : (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                                {goals.map((goal) => (
                                    <GoalCard
                                        key={goal.id}
                                        goal={goal}
                                        onEdit={() => {
                                            setEditingGoal(goal);
                                            setIsGoalDialogOpen(true);
                                        }}
                                        onDelete={() => handleDeleteGoal(goal.id)}
                                    />
                                ))}
                            </div>
                        )}
                    </TabsContent>

                    {/* Approvals Tab */}
                    <TabsContent value="approvals">
                        <ApprovalQueue
                            items={approvals}
                            onQuickApprove={async (id) => {
                                try {
                                    await agentService.approveAction(id);
                                    toast.success('Đã duyệt hành động');
                                    fetchAll();
                                } catch { toast.error('Không thể duyệt'); }
                            }}
                            onQuickReject={async (id) => {
                                try {
                                    await agentService.rejectAction(id);
                                    toast.success('Đã từ chối hành động');
                                    fetchAll();
                                } catch { toast.error('Không thể từ chối'); }
                            }}
                        />
                    </TabsContent>

                    {/* Audit Log Tab */}
                    <TabsContent value="audit">
                        <AuditLogViewer
                            logs={auditLogs}
                        />
                    </TabsContent>

                    {/* Rules Tab */}
                    <TabsContent value="rules">
                        <RuleBuilder
                            rules={rules}
                            onCreateRule={async (data) => {
                                try {
                                    await agentService.createRule(data);
                                    toast.success('Đã tạo quy tắc mới');
                                    fetchAll();
                                } catch { toast.error('Không thể tạo quy tắc'); }
                            }}
                            onDeleteRule={async (id) => {
                                try {
                                    await agentService.deleteRule(id);
                                    toast.success('Đã xóa quy tắc');
                                    fetchAll();
                                } catch { toast.error('Không thể xóa'); }
                            }}
                            onToggleActive={async (id) => {
                                try {
                                    await agentService.toggleRule(id);
                                    toast.success('Đã cập nhật trạng thái');
                                    fetchAll();
                                } catch { toast.error('Không thể cập nhật'); }
                            }}
                            onFetchLogs={async (ruleId) => {
                                const raw = await agentService.getRuleLogs(ruleId);
                                return raw.map((r: any) => ({
                                    id: r.id,
                                    ruleId: r.rule_id,
                                    triggerEvent: r.trigger_event,
                                    actionTaken: r.action_taken,
                                    result: r.result,
                                    createdAt: r.created_at,
                                }));
                            }}
                        />
                    </TabsContent>
                </Tabs>

            {/* Dialogs */}
            <GoalDialog
                open={isGoalDialogOpen}
                onOpenChange={(open) => {
                    setIsGoalDialogOpen(open);
                    if (!open) setEditingGoal(undefined);
                }}
                goal={editingGoal}
                onSubmit={handleSaveGoal}
            />

            <MemoryDrawer
                isOpen={showMemory}
                onClose={() => setShowMemory(false)}
                memories={memories}
                onRefresh={async () => {
                    try {
                        const data = await agentService.getMemories();
                        setMemories(data);
                    } catch (e) {
                        console.error('Failed to fetch memories', e);
                    }
                }}
                onEdit={async (id, value) => {
                    try {
                        await agentService.updateMemory(id, value);
                        toast.success('Đã cập nhật bộ nhớ');
                        const data = await agentService.getMemories();
                        setMemories(data);
                    } catch { toast.error('Không thể cập nhật'); }
                }}
                onForget={async (id) => {
                    try {
                        await agentService.deleteMemory(id);
                        toast.success('Đã xóa bộ nhớ');
                        const data = await agentService.getMemories();
                        setMemories(data);
                    } catch { toast.error('Không thể xóa'); }
                }}
                onAddMemory={async (memory) => {
                    try {
                        await agentService.createMemory(memory);
                        toast.success('Đã thêm bộ nhớ mới');
                        const data = await agentService.getMemories();
                        setMemories(data);
                    } catch { toast.error('Không thể thêm'); }
                }}
            />
          </div>
        </AppLayout>
    );
}
