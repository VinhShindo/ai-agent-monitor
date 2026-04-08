import { AppLayout } from '@/components/layout/AppLayout';
import { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import {
    GovernanceConsole,
    type SystemMetric,
    type AgentActivityLog,
    type PolicyRule,
} from '@/components/agent';
import { agentService } from '@/services/agent.service';
import { adminService } from '@/services/admin.service';

function buildMetricsFromMonitoring(m: any): SystemMetric[] {
    return [
        { id: 'm1', label: 'Trạng thái DB', value: m.status === 'healthy' ? 100 : 0, unit: '%', trend: 'stable', status: m.database === 'connected' ? 'healthy' : 'critical' },
        { id: 'm2', label: 'Sinh viên', value: m.students_count ?? 0, unit: 'SV', trend: 'stable', status: 'healthy' },
        { id: 'm3', label: 'Giảng viên', value: m.lecturers_count ?? 0, unit: 'GV', trend: 'stable', status: 'healthy' },
        { id: 'm4', label: 'Người dùng', value: m.users_count ?? 0, unit: 'users', trend: 'stable', status: 'healthy' },
        { id: 'm5', label: 'RAM', value: parseFloat(m.memory_usage) || 0, unit: '%', trend: 'stable', status: parseFloat(m.memory_usage) > 85 ? 'warning' : 'healthy' },
        { id: 'm6', label: 'CPU', value: parseFloat(m.cpu_usage) || 0, unit: '%', trend: 'stable', status: parseFloat(m.cpu_usage) > 80 ? 'warning' : 'healthy' },
    ];
}

export default function AdminAgentPanel() {
    const [metrics, setMetrics] = useState<SystemMetric[]>([]);
    const [activityLogs, setActivityLogs] = useState<AgentActivityLog[]>([]);
    const [policies, setPolicies] = useState<PolicyRule[]>([]);
    const [loading, setLoading] = useState(true);

    const fetchData = useCallback(async () => {
        setLoading(true);
        try {
            const [monitoringRes, auditLogsRes, rulesRes, aiLogsRes] = await Promise.allSettled([
                adminService.getMonitoring(),
                agentService.getAuditLogs(20),
                agentService.getRules(),
                adminService.getAILogs({ limit: 20, offset: 0 }),
            ]);

            if (monitoringRes.status === 'fulfilled') {
                setMetrics(buildMetricsFromMonitoring(monitoringRes.value));
            } else {
                setMetrics([]);
                toast.error('Không tải được Monitoring');
            }

            if (auditLogsRes.status === 'fulfilled' && auditLogsRes.value.length > 0) {
                setActivityLogs(auditLogsRes.value.map((log) => ({
                    id: String(log.id),
                    agentName: log.actorType === 'agent' ? 'AI Agent' : (log.userName ?? 'System'),
                    action: log.actionDescription ?? log.actionType,
                    target: log.entityType ? `${log.entityType}${log.entityId ? ' #' + log.entityId : ''}` : '—',
                    timestamp: log.createdAt,
                    status: 'success' as const,
                    details: undefined,
                })));
            } else if (aiLogsRes.status === 'fulfilled' && aiLogsRes.value.logs.length > 0) {
                setActivityLogs(aiLogsRes.value.logs.map((log) => ({
                    id: `ai-${log.id}`,
                    agentName: log.agent_type || 'AI Agent',
                    action: log.query?.slice(0, 120) || 'AI interaction',
                    target: log.user_id ? `user #${log.user_id}` : '—',
                    timestamp: log.created_at,
                    status: 'success' as const,
                    details: log.response?.slice(0, 200),
                })));
            } else {
                setActivityLogs([]);
            }

            if (rulesRes.status === 'fulfilled') {
                setPolicies(rulesRes.value.map((r) => ({
                    id: String(r.id),
                    name: r.name,
                    description: `${r.triggerType} → ${r.actionType}`,
                    scope: 'system' as const,
                    isEnabled: r.isActive,
                    lastTriggered: r.lastRunAt ?? undefined,
                    triggerCount: r.runCount ?? 0,
                })));
            } else {
                setPolicies([]);
            }
        } catch (err) {
            toast.error('Không thể tải dữ liệu Governance');
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => { fetchData(); }, [fetchData]);

    const handleTogglePolicy = async (id: string) => {
        try {
            await agentService.toggleRule(Number(id));
            setPolicies((prev) => prev.map((p) => p.id === id ? { ...p, isEnabled: !p.isEnabled } : p));
            const policy = policies.find((p) => p.id === id);
            toast.success(`${policy?.isEnabled ? 'Tắt' : 'Bật'} rule "${policy?.name}"`);
        } catch {
            toast.error('Không thể thay đổi trạng thái rule');
        }
    };

    return (
        <AppLayout
            title="AI Governance Console"
            subtitle="Giám sát và quản trị hệ thống AI Agent toàn trường"
        >
            {loading ? (
                <div className="flex items-center justify-center py-20 text-muted-foreground">
                    <span className="animate-spin mr-2">⟳</span>Đang tải dữ liệu...
                </div>
            ) : (
                <GovernanceConsole
                    metrics={metrics}
                    activityLogs={activityLogs}
                    policies={policies}
                    onTogglePolicy={handleTogglePolicy}
                />
            )}
        </AppLayout>
    );
}
