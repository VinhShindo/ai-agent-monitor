// Agent UI Components
// True AI Agent System for Academic Advising + Class Management

export { GoalChips, GoalChipsCompact, type Goal } from './GoalChips';
export { PlanStepper, PlanStepperMini, type Plan, type PlanStep, type StepStatus } from './PlanStepper';
export { ActionCard, ActionCardMini, type AgentAction, type ActionStatus, type RiskLevel } from './ActionCard';
export { EvidenceDrawer, EvidenceInline, type Evidence, type EvidenceType } from './EvidenceDrawer';
export { ApprovalQueue, ApprovalQueueMini, type ApprovalItem, type ApprovalPriority } from './ApprovalQueue';
export { MemoryDrawer, type AgentMemoryItem, type MemoryType, type MemorySource } from './MemoryDrawer';
export { AuditLogViewer, type AuditLogEntry, type AuditActionType } from './AuditLogViewer';
export { RuleBuilder, type AutomationRule, type RuleLog, type RuleMode } from './RuleBuilder';
export { DegreeMap, type DegreeMapCourse, type DegreeMapGroup, type CourseStatus } from './DegreeMap';
export { WhatIfSimulator, type WhatIfCourse, type WhatIfResult } from './WhatIfSimulator';
export { RiskDetectionPanel, type RiskAlert, type RecoveryAction, type RiskCategory } from './RiskDetectionPanel';
export { StudyCoach, type StudyTask, type WeeklyGoal, type StudyTip, type StudyCoachData } from './StudyCoach';
export { GradingAssistant, type StudentGradeRow, type GradeInsight, type GradeDistribution } from './GradingAssistant';
export { InterventionPlanner, type AtRiskStudent, type RiskFactor, type SuggestedAction, type InterventionUrgency } from './InterventionPlanner';
export { InboxTriage, type InboxMessage, type MessageCategory, type MessagePriority } from './InboxTriage';
export { CourseSetupWizard, type CourseSetupData } from './CourseSetupWizard';
export { ContentBuilderStudio, type ContentItem, type ContentTemplate, type ContentType } from './ContentBuilderStudio';
export { CaseManagement, type AdvisingCase, type CaseStatus, type CasePriority } from './CaseManagement';
export { MeetingCopilot, type MeetingSession, type MeetingNote, type FollowUpAction } from './MeetingCopilot';
export { EarlyWarningDashboard, type StudentWarning, type ClassSummary, type WarningLevel, type TrendDirection } from './EarlyWarningDashboard';
export { GovernanceConsole, type SystemMetric, type AgentActivityLog, type PolicyRule } from './GovernanceConsole';
