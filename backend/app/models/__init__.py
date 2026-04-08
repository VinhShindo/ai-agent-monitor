from app.models.user import User, Role, LoginHistory
from app.models.academic import (
    Cohort, Major, CohortMajor, Course, CoursePrerequisite,
    Curriculum, Term, ClassAdmin, CourseSection
)
from app.models.student import Student, Enrollment, Grade, Attendance, StudentAIPlan
from app.models.lecturer import Lecturer
from app.models.finance import StudentFinanceSummary, FinanceTransaction
from app.models.document import Document, DocumentTag
from app.models.advising import AdvisingSession, Notification
from app.models.conversation import (
    ConversationSession,
    ConversationMessage,
    UserMemory,
    EpisodicMemory,
)
from app.models.task import Task, TaskType, TaskStatus, TaskPriority
from app.models.approval import ApprovalRequest, ApprovalStatus, ApprovalType

# New AI Agent System Models
from app.models.goal import Goal, GoalType, GoalStatus
from app.models.agent_memory import AgentMemory, MemoryType, MemorySource
from app.models.agent_plan import AgentPlan, PlanType, PlanStatus, StepStatus
from app.models.agent_action import AgentAction, ActionType, ActionStatus, RiskLevel
from app.models.evidence import EvidenceRecord, EvidenceType
from app.models.audit_log import AuditLog, AuditActionType
from app.models.automation_rule import AutomationRule, RuleType, RuleMode, TriggerType, RuleLog
from app.models.ai_config import AIConfig

# Phase 6 Models - Team Management & Advisor Scheduling
from app.models.team import Team, TeamMember, TeamActivity, TeamStatus, TeamRole, ContributionLevel
from app.models.advising_schedule import AdvisorSchedule, MeetingSlot, AdvisingMeeting, MeetingStatus, SlotStatus

# Quiz System Models
from app.models.quiz import Quiz, Question, QuizAttempt, AttemptAnswer, QuizStatus, QuestionType, AttemptStatus

# Social Chat System Models
from app.models.social_chat import (
    ChatGroup, ChatGroupMember, ChatMessage,
    MessageReaction, ChatPoll, ChatInvitation,
    GroupType, GroupVisibility, MemberRole, MessageType
)

# New: Course Feedback & Direct Messages
from app.models.feedback import CourseFeedback
from app.models.direct_message import DirectMessage

# Zalo Agent Models
from app.models.zalo_agent import (
    ZaloGroup, ZaloGroupMember, ZaloMessage,
    ZaloEvent, ZaloReminder, ZaloAgentSession
)

__all__ = [
    "User", "Role",
    "Cohort", "Major", "CohortMajor", "Course", "CoursePrerequisite",
    "Curriculum", "Term", "ClassAdmin", "CourseSection",
    "Student", "Enrollment", "Grade", "Attendance", "StudentAIPlan",
    "Lecturer",
    "StudentFinanceSummary", "FinanceTransaction",
    "Document", "DocumentTag",
    "AdvisingSession", "Notification",
    "ConversationSession", "ConversationMessage",
    "UserMemory", "EpisodicMemory",
    "Task", "TaskType", "TaskStatus", "TaskPriority",
    "ApprovalRequest", "ApprovalStatus", "ApprovalType",
    # New AI Agent System Models
    "Goal", "GoalType", "GoalStatus",
    "AgentMemory", "MemoryType", "MemorySource",
    "AgentPlan", "PlanType", "PlanStatus", "StepStatus",
    "AgentAction", "ActionType", "ActionStatus", "RiskLevel",
    "EvidenceRecord", "EvidenceType",
    "AuditLog", "AuditActionType",
    "AutomationRule", "RuleType", "RuleMode", "TriggerType", "RuleLog",
    "AIConfig",
    # Phase 6 Models
    "Team", "TeamMember", "TeamActivity", "TeamStatus", "TeamRole", "ContributionLevel",
    "AdvisorSchedule", "MeetingSlot", "AdvisingMeeting", "MeetingStatus", "SlotStatus",
    # Social Chat System Models
    "ChatGroup", "ChatGroupMember", "ChatMessage",
    "MessageReaction", "ChatPoll", "ChatInvitation",
    "GroupType", "GroupVisibility", "MemberRole", "MessageType",
    # Feature additions
    "CourseFeedback",
    "DirectMessage",
    # Zalo Agent Models
    "ZaloGroup", "ZaloGroupMember", "ZaloMessage",
    "ZaloEvent", "ZaloReminder", "ZaloAgentSession",
]
