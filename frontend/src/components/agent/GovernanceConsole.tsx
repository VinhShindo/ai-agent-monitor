import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
    Settings, Shield, Users, Activity,
    CheckCircle2, AlertTriangle, Database,
    ChevronRight, Sparkles, Eye, Lock,
    BarChart3, Clock, Globe, TrendingUp
} from 'lucide-react';
import { useState, useMemo } from 'react';

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────
export interface SystemMetric {
    id: string;
    label: string;
    value: number;
    unit: string;
    trend: 'up' | 'down' | 'stable';
    status: 'healthy' | 'warning' | 'critical';
}

export interface AgentActivityLog {
    id: string;
    agentName: string;
    action: string;
    target: string;
    timestamp: string;
    status: 'success' | 'error' | 'pending';
    details?: string;
}

export interface PolicyRule {
    id: string;
    name: string;
    description: string;
    scope: 'system' | 'student' | 'lecturer' | 'advisor';
    isEnabled: boolean;
    lastTriggered?: string;
    triggerCount: number;
}

interface GovernanceConsoleProps {
    metrics: SystemMetric[];
    activityLogs: AgentActivityLog[];
    policies: PolicyRule[];
    onTogglePolicy?: (id: string) => void;
    className?: string;
}

// ─────────────────────────────────────────────
// Config
// ─────────────────────────────────────────────
const statusConfig = {
    healthy: { color: 'text-emerald-600', bg: 'bg-emerald-50', dot: 'bg-emerald-500' },
    warning: { color: 'text-amber-600', bg: 'bg-amber-50', dot: 'bg-amber-500' },
    critical: { color: 'text-red-600', bg: 'bg-red-50', dot: 'bg-red-500' },
};

const trendSymbols = { up: '↑', down: '↓', stable: '→' };
const trendColors = { up: 'text-emerald-500', down: 'text-red-500', stable: 'text-slate-400' };

const scopeColors: Record<string, string> = {
    system: 'bg-slate-100 text-slate-700',
    student: 'bg-blue-100 text-blue-700',
    lecturer: 'bg-violet-100 text-violet-700',
    advisor: 'bg-emerald-100 text-emerald-700',
};

// ─────────────────────────────────────────────
// Metric Card
// ─────────────────────────────────────────────
function MetricCard({ metric }: { metric: SystemMetric }) {
    const st = statusConfig[metric.status];
    return (
        <Card className={cn('transition-shadow hover:shadow-sm', st.bg)}>
            <CardContent className="p-3">
                <div className="flex items-center justify-between">
                    <span className="text-[10px] text-slate-500 uppercase tracking-wide">{metric.label}</span>
                    <div className={cn('h-2 w-2 rounded-full', st.dot)} />
                </div>
                <div className="flex items-baseline gap-1 mt-1">
                    <span className={cn('text-lg font-bold', st.color)}>{metric.value}</span>
                    <span className="text-[10px] text-slate-400">{metric.unit}</span>
                    <span className={cn('text-xs ml-auto', trendColors[metric.trend])}>
                        {trendSymbols[metric.trend]}
                    </span>
                </div>
            </CardContent>
        </Card>
    );
}

// ─────────────────────────────────────────────
// Activity Log
// ─────────────────────────────────────────────
function ActivityLogItem({ log }: { log: AgentActivityLog }) {
    return (
        <div className="flex items-start gap-2 py-2 px-3 border-b last:border-0 hover:bg-slate-50/50">
            <div className={cn(
                'h-5 w-5 rounded-full flex items-center justify-center shrink-0 mt-0.5',
                log.status === 'success' ? 'bg-emerald-100' :
                    log.status === 'error' ? 'bg-red-100' : 'bg-amber-100'
            )}>
                {log.status === 'success' ? <CheckCircle2 className="h-3 w-3 text-emerald-600" /> :
                    log.status === 'error' ? <AlertTriangle className="h-3 w-3 text-red-600" /> :
                        <Clock className="h-3 w-3 text-amber-600" />}
            </div>
            <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1.5">
                    <code className="text-[9px] px-1 py-0.5 bg-slate-100 rounded font-mono">{log.agentName}</code>
                    <span className="text-[10px] text-slate-600 truncate">{log.action}</span>
                </div>
                <p className="text-[9px] text-slate-400 mt-0.5">
                    {log.target} • {new Date(log.timestamp).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                </p>
            </div>
        </div>
    );
}

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────
export function GovernanceConsole({
    metrics,
    activityLogs,
    policies,
    onTogglePolicy,
    className,
}: GovernanceConsoleProps) {
    const [showAllLogs, setShowAllLogs] = useState(false);
    const visibleLogs = showAllLogs ? activityLogs : activityLogs.slice(0, 8);

    const healthySystems = metrics.filter(m => m.status === 'healthy').length;
    const warningSystems = metrics.filter(m => m.status === 'warning').length;
    const criticalSystems = metrics.filter(m => m.status === 'critical').length;

    return (
        <div className={cn('space-y-5', className)}>
            {/* Header */}
            <div className="flex items-start justify-between">
                <div>
                    <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                        <Settings className="h-4 w-4 text-slate-500" />
                        Governance Console
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">Quản trị hệ thống AI Agent</p>
                </div>
                <div className="flex items-center gap-1.5">
                    <Badge className={cn('text-[9px]', healthySystems > 0 ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100')}>{healthySystems} OK</Badge>
                    {warningSystems > 0 && <Badge className="text-[9px] bg-amber-100 text-amber-700"><AlertTriangle className="h-3 w-3 mr-1" />{warningSystems}</Badge>}
                    {criticalSystems > 0 && <Badge className="text-[9px] bg-red-100 text-red-700">{criticalSystems} !</Badge>}
                </div>
            </div>

            {/* Metrics */}
            <div className="grid grid-cols-4 gap-2">
                {metrics.length > 0 ? (
                    metrics.map(m => <MetricCard key={m.id} metric={m} />)
                ) : (
                    <div className="col-span-4 rounded-lg border border-dashed bg-slate-50 p-4 text-xs text-slate-500">
                        Chưa có dữ liệu hệ thống để hiển thị. Kiểm tra kết nối API Monitoring.
                    </div>
                )}
            </div>

            {/* Policies */}
            <div>
                <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                    <Shield className="h-3.5 w-3.5 text-violet-500" />
                    Chính sách ({policies.length})
                </h4>
                <div className="space-y-1.5">
                    {policies.length === 0 && (
                        <div className="rounded-lg border border-dashed bg-slate-50 p-4 text-xs text-slate-500">
                            Chưa có policy/rule nào được cấu hình.
                        </div>
                    )}
                    {policies.map(policy => (
                        <div
                            key={policy.id}
                            className={cn(
                                'flex items-center gap-3 p-2.5 rounded-lg border transition-all',
                                policy.isEnabled ? 'bg-white' : 'bg-slate-50 opacity-70'
                            )}
                        >
                            <button
                                className={cn(
                                    'h-4 w-8 rounded-full relative transition-colors shrink-0',
                                    policy.isEnabled ? 'bg-emerald-500' : 'bg-slate-300'
                                )}
                                onClick={() => onTogglePolicy?.(policy.id)}
                            >
                                <div className={cn(
                                    'h-3 w-3 rounded-full bg-white absolute top-0.5 transition-all',
                                    policy.isEnabled ? 'left-4' : 'left-0.5'
                                )} />
                            </button>
                            <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-2">
                                    <span className="text-xs font-medium text-slate-900">{policy.name}</span>
                                    <Badge className={cn('text-[8px] h-3.5 px-1', scopeColors[policy.scope])}>{policy.scope}</Badge>
                                </div>
                                <p className="text-[10px] text-slate-400 mt-0.5">{policy.description}</p>
                            </div>
                            <div className="text-right shrink-0">
                                <p className="text-[9px] text-slate-500">{policy.triggerCount} lần</p>
                                {policy.lastTriggered && (
                                    <p className="text-[8px] text-slate-400">
                                        {new Date(policy.lastTriggered).toLocaleDateString('vi-VN')}
                                    </p>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Activity Log */}
            <div>
                <div className="flex items-center justify-between mb-2">
                    <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wide flex items-center gap-1.5">
                        <Activity className="h-3.5 w-3.5 text-blue-500" />
                        Nhật ký hoạt động ({activityLogs.length})
                    </h4>
                    {activityLogs.length > 8 && (
                        <Button
                            variant="ghost"
                            size="sm"
                            className="h-5 text-[9px] px-2"
                            onClick={() => setShowAllLogs(!showAllLogs)}
                        >
                            {showAllLogs ? 'Thu gọn' : `Xem tất cả (${activityLogs.length})`}
                        </Button>
                    )}
                </div>
                <Card>
                    <CardContent className="p-0 divide-y">
                        {visibleLogs.length === 0 && (
                            <div className="p-4 text-xs text-slate-500">
                                Chưa có nhật ký hoạt động Agent.
                            </div>
                        )}
                        {visibleLogs.map(log => (
                            <ActivityLogItem key={log.id} log={log} />
                        ))}
                    </CardContent>
                </Card>
            </div>
        </div>
    );
}

export default GovernanceConsole;
