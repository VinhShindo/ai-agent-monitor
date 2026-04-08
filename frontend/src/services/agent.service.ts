import { api } from '@/lib/api';
import type { Goal } from '@/components/agent/GoalChips';
import type { Plan } from '@/components/agent/PlanStepper';
import type { AgentAction } from '@/components/agent/ActionCard';
import type { Evidence } from '@/components/agent/EvidenceDrawer';
import type { AgentMemoryItem } from '@/components/agent/MemoryDrawer';
import type { ApprovalItem } from '@/components/agent/ApprovalQueue';
import type { AuditLogEntry } from '@/components/agent/AuditLogViewer';
import type { AutomationRule } from '@/components/agent/RuleBuilder';

// Re-export types for convenience
export type { Goal, Plan, AgentAction, Evidence, AgentMemoryItem, ApprovalItem, AuditLogEntry };

export const mapPlan = (p: any): Plan => ({
    ...p,
    planType: p.plan_type,
    status: p.status?.toLowerCase(),
    startedAt: p.started_at,
    completedAt: p.completed_at,
    estimatedDuration: p.estimated_duration,
    steps: p.steps?.map((s: any) => ({
        ...s,
        // Map backend status to frontend status
        status: ((): any => {
            const sLower = s.status?.toLowerCase();
            if (sLower === 'in_progress') return 'running';
            if (sLower === 'completed') return 'done';
            return sLower || 'pending';
        })(),
        startedAt: s.started_at,
        completedAt: s.completed_at,
        estimatedDuration: s.estimated_duration,
    })) || [],
});

const GOALS_ENDPOINT = '/api/v2/goals/';
const MEMORY_ENDPOINT = '/api/v2/memory/';

const mapGoal = (g: any): Goal => ({
    ...g,
    type: g.goal_type || g.type,
    targetValue: g.target_value,
    currentValue: g.current_value,
});

export const agentService = {
    // Goals
    async getGoals(): Promise<Goal[]> {
        const goals = await api.get<any[]>(GOALS_ENDPOINT);
        return goals.map(mapGoal);
    },

    async createGoal(data: Partial<Goal>): Promise<Goal> {
        const payload = {
            ...data,
            goal_type: data.type,
            target_value: data.targetValue,
            // current_value is read-only usually or managed by backend
        };
        const g = await api.post<any>(GOALS_ENDPOINT, payload);
        return mapGoal(g);
    },

    async updateGoal(id: number | string, data: Partial<Goal>): Promise<Goal> {
        const payload = {
            ...data,
            goal_type: data.type, // usually optional in update
            target_value: data.targetValue,
        };
        const g = await api.patch<any>(`/api/v2/goals/${id}`, payload);
        return mapGoal(g);
    },

    async deleteGoal(id: number | string): Promise<void> {
        await api.delete(`/api/v2/goals/${id}`);
    },

    // Plans
    async getPlan(id: number | string): Promise<Plan> {
        const p = await api.get<any>(`/api/v2/plans/${id}`);
        return mapPlan(p);
    },

    async createPlan(data: any): Promise<Plan> {
        const p = await api.post<any>('/api/v2/plans', data);
        return mapPlan(p);
    },

    async startPlan(id: number | string): Promise<Plan> {
        const p = await api.post<any>(`/api/v2/plans/${id}/start`);
        return mapPlan(p);
    },

    async pausePlan(id: number | string): Promise<Plan> {
        const p = await api.post<any>(`/api/v2/plans/${id}/pause`);
        return mapPlan(p);
    },

    async resumePlan(id: number | string): Promise<Plan> {
        const p = await api.post<any>(`/api/v2/plans/${id}/resume`);
        return mapPlan(p);
    },

    async cancelPlan(id: number | string): Promise<Plan> {
        const p = await api.post<any>(`/api/v2/plans/${id}/cancel`);
        return mapPlan(p);
    },

    async updateStepStatus(planId: number | string, stepIndex: number, status: string, reason?: string): Promise<Plan> {
        const p = await api.patch<any>(`/api/v2/plans/${planId}/steps/${stepIndex}/status`, { status, reason });
        return mapPlan(p);
    },

    async simulatePlan(id: number | string, params: any): Promise<Plan> {
        const p = await api.post<any>(`/api/v2/plans/${id}/simulate`, { params });
        return mapPlan(p);
    },

    // Actions
    async getPendingActions(): Promise<ApprovalItem[]> {
        const actions = await api.get<AgentAction[]>('/api/v2/actions?status=pending_approval');
        // Map AgentAction to ApprovalItem
        return actions.map(action => {
            const typedAction = action as any;
            return {
                id: action.id,
                type: 'action',
                title: action.title,
                description: action.description || '',
                createdAt: typedAction.created_at || new Date().toISOString(),
                priority: (typedAction.priority || 'medium') as any,
                requester: 'Hệ thống Agent',
                requesterType: 'agent',
                data: action
            };
        });
    },

    async approveAction(id: number | string): Promise<void> {
        return api.post(`/api/v2/actions/${id}/approve`);
    },

    async rejectAction(id: number | string, reason?: string): Promise<void> {
        return api.post(`/api/v2/actions/${id}/reject`, { reason });
    },

    // Audit
    async getAuditLogs(limit = 50): Promise<AuditLogEntry[]> {
        const logs = await api.get<any[]>('/api/v2/audit', { limit });
        return logs.map(log => ({
            id: log.id, // Number
            userId: log.user_id,
            userName: log.user_email,
            actorType: 'user', // Default, should infer from log details
            actionType: log.action_type,
            actionDescription: log.details?.description || log.action_type,
            entityType: log.entity_type,
            entityId: log.entity_id,
            canUndo: true, // Assume true for now
            createdAt: log.created_at,
            details: log.details || {}
        }));
    },

    // Memory
    async getMemories(): Promise<AgentMemoryItem[]> {
        const memories = await api.get<any[]>(MEMORY_ENDPOINT);
        return memories.map(m => ({
            id: m.id,
            key: m.key,
            value: typeof m.value === 'string' ? m.value : JSON.stringify(m.value),
            type: m.memory_type,
            source: m.source,
            confidence: m.confidence,
            lastUpdated: m.updated_at,
            isEditable: m.is_editable ?? true,
            isDeletable: m.is_editable ?? true,
            isActive: m.is_active ?? true,
            context: m.context ? JSON.stringify(m.context) : undefined,
            tags: m.tags || []
        }));
    },

    async updateMemory(id: number, value: any): Promise<void> {
        const payload: any = {};
        if (typeof value === 'string') {
            try {
                payload.value = JSON.parse(value);
            } catch {
                payload.value = { text: value };
            }
        } else {
            payload.value = value;
        }
        await api.patch(`/api/v2/memory/${id}`, payload);
    },

    async deleteMemory(id: number): Promise<void> {
        await api.delete(`/api/v2/memory/${id}`);
    },

    async createMemory(data: Partial<AgentMemoryItem>): Promise<void> {
        const payload = {
            key: data.key || 'user_note',
            value: typeof data.value === 'string'
                ? (() => { try { return JSON.parse(data.value); } catch { return { text: data.value }; } })()
                : data.value || {},
            memory_type: data.type || 'fact',
            source: 'user_input',
            confidence: data.confidence ?? 1.0,
            tags: data.tags || [],
        };
        await api.post(MEMORY_ENDPOINT, payload);
    },

    // Evidence
    async getEvidence(actionId?: string): Promise<Evidence[]> {
        const url = actionId ? `/api/v2/evidence/action/${actionId}` : '/api/v2/evidence';
        return api.get<Evidence[]>(url);
    },

    // Rules (Automation)
    async getRules(): Promise<AutomationRule[]> {
        const rules = await api.get<any[]>('/api/v2/rules');
        return rules.map(r => ({
            id: r.id,
            name: r.name,
            ruleType: r.rule_type,
            triggerType: r.trigger_type,
            triggerCondition: r.trigger_condition || {},
            actionType: r.action_type,
            actionConfig: r.action_config || {},
            requiresApproval: r.requires_approval ?? true,
            mode: r.mode || 'assisted',
            isActive: r.is_active ?? true,
            runCount: r.run_count || 0,
            maxRunsPerDay: r.max_runs_per_day || 10,
            lastRunAt: r.last_run_at,
            createdAt: r.created_at,
        }));
    },

    async createRule(data: Partial<AutomationRule>): Promise<void> {
        const payload = {
            name: data.name,
            trigger_type: data.triggerType || 'event_based',
            trigger_condition: data.triggerCondition || {},
            action_type: data.actionType || 'send_notification',
            action_config: data.actionConfig || {},
            requires_approval: data.requiresApproval ?? true,
            mode: data.mode || 'assisted',
            is_active: data.isActive ?? true,
            max_runs_per_day: data.maxRunsPerDay || 10,
        };
        await api.post('/api/v2/rules', payload);
    },

    async updateRule(id: number, data: Partial<AutomationRule>): Promise<void> {
        const payload: Record<string, any> = {};
        if (data.name !== undefined) payload.name = data.name;
        if (data.triggerCondition !== undefined) payload.trigger_condition = data.triggerCondition;
        if (data.actionConfig !== undefined) payload.action_config = data.actionConfig;
        if (data.requiresApproval !== undefined) payload.requires_approval = data.requiresApproval;
        if (data.mode !== undefined) payload.mode = data.mode;
        if (data.isActive !== undefined) payload.is_active = data.isActive;
        if (data.maxRunsPerDay !== undefined) payload.max_runs_per_day = data.maxRunsPerDay;
        await api.patch(`/api/v2/rules/${id}`, payload);
    },

    async deleteRule(id: number): Promise<void> {
        await api.delete(`/api/v2/rules/${id}`);
    },

    async toggleRule(id: number): Promise<void> {
        await api.post(`/api/v2/rules/${id}/toggle`);
    },

    async getRuleLogs(ruleId: number): Promise<any[]> {
        return api.get<any[]>(`/api/v2/rules/${ruleId}/logs`);
    },
};
