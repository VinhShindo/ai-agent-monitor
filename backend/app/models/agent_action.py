"""
Agent Action Model
Represents executable actions with preview, approval, and undo capabilities
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
import enum

from app.database import Base


class ActionType(str, enum.Enum):
    """Types of agent actions"""
    # Student-related
    REGISTER_COURSE = "register_course"
    DROP_COURSE = "drop_course"
    CREATE_STUDY_PLAN = "create_study_plan"
    SEND_REMINDER = "send_reminder"
    SCHEDULE_MEETING = "schedule_meeting"
    
    # Class management
    CREATE_ANNOUNCEMENT = "create_announcement"
    CREATE_ASSIGNMENT = "create_assignment"
    CREATE_QUIZ = "create_quiz"
    CREATE_RUBRIC = "create_rubric"
    SUGGEST_GRADE = "suggest_grade"
    SEND_WARNING = "send_warning"
    SEND_FEEDBACK = "send_feedback"
    
    # Intervention
    FLAG_AT_RISK = "flag_at_risk"
    CREATE_INTERVENTION = "create_intervention"
    ASSIGN_TUTORING = "assign_tutoring"
    
    # Administrative
    APPROVE_REQUEST = "approve_request"
    REJECT_REQUEST = "reject_request"
    GENERATE_REPORT = "generate_report"
    
    # General
    SEND_MESSAGE = "send_message"
    SEND_EMAIL = "send_email"
    CREATE_TASK = "create_task"
    UPDATE_RECORD = "update_record"
    CUSTOM = "custom"


class ActionStatus(str, enum.Enum):
    """Action lifecycle states"""
    PENDING = "pending"  # Created, not yet approved
    PENDING_APPROVAL = "pending_approval"  # Awaiting user approval
    APPROVED = "approved"  # Approved, ready to execute
    REJECTED = "rejected"  # Rejected by approver
    SCHEDULED = "scheduled"  # Scheduled for later
    EXECUTING = "executing"  # Currently executing
    EXECUTED = "executed"  # Successfully executed
    FAILED = "failed"  # Execution failed
    CANCELLED = "cancelled"  # Cancelled
    UNDONE = "undone"  # Undone after execution


class RiskLevel(str, enum.Enum):
    """Risk level of action impact"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentAction(Base):
    """
    Agent Action model for executable actions
    Supports preview, approval workflow, and undo
    """
    __tablename__ = "agent_actions"

    id = Column(Integer, primary_key=True, index=True)
    
    # Relationships
    plan_id = Column(Integer, ForeignKey("agent_plans.id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_by_agent = Column(String(100))  # Which agent created this
    
    # Action definition
    action_type = Column(SQLEnum(ActionType), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Target
    target_entity_type = Column(String(50))  # student, enrollment, grade, etc.
    target_entity_id = Column(Integer)
    target_user_ids = Column(JSON)  # List of affected user IDs
    
    # Action details
    payload = Column(JSON, nullable=False)  # Action parameters
    preview_data = Column(JSON)  # Data for preview display
    
    # Impact assessment
    impact_summary = Column(Text)
    affected_count = Column(Integer, default=0)  # Number of affected entities
    risk_level = Column(SQLEnum(RiskLevel), default=RiskLevel.LOW)
    risks = Column(JSON)  # Identified risks
    alternatives = Column(JSON)  # Alternative options
    
    # Status and approval
    status = Column(SQLEnum(ActionStatus), default=ActionStatus.PENDING, nullable=False)
    requires_approval = Column(Boolean, default=True)
    approval_id = Column(Integer, ForeignKey("approval_requests.id"), index=True)
    approved_by_id = Column(Integer, ForeignKey("users.id"))
    
    # Execution
    executed_at = Column(DateTime)
    execution_result = Column(JSON)
    execution_error = Column(Text)
    
    # Undo capability
    can_undo = Column(Boolean, default=False)
    undo_payload = Column(JSON)  # How to undo
    undone_at = Column(DateTime)
    undo_action_id = Column(Integer, ForeignKey("agent_actions.id"))
    
    # Scheduling
    scheduled_for = Column(DateTime)  # When to execute
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Extra
    tags = Column(JSON, default=list)
    extra_data = Column(JSON)
    
    # Relationships
    plan = relationship("AgentPlan", backref="actions")
    user = relationship("User", foreign_keys=[user_id], backref="agent_actions")
    approved_by = relationship("User", foreign_keys=[approved_by_id])
    approval = relationship("ApprovalRequest", backref="action")
    undo_action = relationship("AgentAction", remote_side=[id], backref="original_action")

    def __repr__(self):
        return f"<AgentAction {self.id}: {self.action_type.value} - {self.status.value}>"

    def to_dict(self, include_preview=False):
        """Convert to dictionary"""
        data = {
            "id": self.id,
            "plan_id": self.plan_id,
            "user_id": self.user_id,
            "created_by_agent": self.created_by_agent,
            "action_type": self.action_type.value if self.action_type else None,
            "title": self.title,
            "description": self.description,
            "target_entity_type": self.target_entity_type,
            "target_entity_id": self.target_entity_id,
            "target_user_ids": self.target_user_ids,
            "impact_summary": self.impact_summary,
            "affected_count": self.affected_count,
            "risk_level": self.risk_level.value if self.risk_level else None,
            "risks": self.risks,
            "alternatives": self.alternatives,
            "status": self.status.value if self.status else None,
            "requires_approval": self.requires_approval,
            "approval_id": self.approval_id,
            "approved_by_id": self.approved_by_id,
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
            "execution_result": self.execution_result,
            "execution_error": self.execution_error,
            "can_undo": self.can_undo,
            "undone_at": self.undone_at.isoformat() if self.undone_at else None,
            "undo_action_id": self.undo_action_id,
            "scheduled_for": self.scheduled_for.isoformat() if self.scheduled_for else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "tags": self.tags,
            "extra_data": self.extra_data,
        }
        if include_preview:
            data["payload"] = self.payload
            data["preview_data"] = self.preview_data
        return data

    def approve(self, approver_id: int):
        """Approve the action"""
        if self.status != ActionStatus.PENDING:
            raise ValueError(f"Cannot approve action in {self.status.value} status")
        self.status = ActionStatus.APPROVED
        self.approved_by_id = approver_id

    def reject(self, reason: str = None):
        """Reject the action"""
        if self.status != ActionStatus.PENDING:
            raise ValueError(f"Cannot reject action in {self.status.value} status")
        self.status = ActionStatus.REJECTED
        if reason:
            self.extra_data = self.extra_data or {}
            self.extra_data["rejection_reason"] = reason

    def execute(self, result: dict = None, error: str = None):
        """Mark action as executed"""
        if self.status not in [ActionStatus.APPROVED, ActionStatus.SCHEDULED, ActionStatus.EXECUTING]:
            raise ValueError(f"Cannot execute action in {self.status.value} status")
        
        self.executed_at = datetime.utcnow()
        if error:
            self.status = ActionStatus.FAILED
            self.execution_error = error
        else:
            self.status = ActionStatus.EXECUTED
            self.execution_result = result

    def schedule(self, scheduled_for: datetime):
        """Schedule action for later execution"""
        if self.status not in [ActionStatus.PENDING, ActionStatus.APPROVED]:
            raise ValueError(f"Cannot schedule action in {self.status.value} status")
        self.status = ActionStatus.SCHEDULED
        self.scheduled_for = scheduled_for

    def undo(self) -> "AgentAction":
        """Create undo action and mark this as undone"""
        if not self.can_undo:
            raise ValueError("This action cannot be undone")
        if self.status != ActionStatus.EXECUTED:
            raise ValueError(f"Cannot undo action in {self.status.value} status")
        
        # Create undo action
        undo = AgentAction(
            plan_id=self.plan_id,
            user_id=self.user_id,
            created_by_agent=self.created_by_agent,
            action_type=ActionType.CUSTOM,
            title=f"Undo: {self.title}",
            description=f"Undo action for: {self.description}",
            target_entity_type=self.target_entity_type,
            target_entity_id=self.target_entity_id,
            payload=self.undo_payload or {},
            status=ActionStatus.PENDING,
            requires_approval=False,  # Undo usually doesn't need approval
            tags=["undo"],
        )
        
        self.status = ActionStatus.UNDONE
        self.undone_at = datetime.utcnow()
        
        return undo

    def cancel(self):
        """Cancel the action"""
        if self.status in [ActionStatus.EXECUTED, ActionStatus.UNDONE]:
            raise ValueError(f"Cannot cancel action in {self.status.value} status")
        self.status = ActionStatus.CANCELLED

    @staticmethod
    def determine_risk_level(action_type: ActionType, affected_count: int) -> RiskLevel:
        """Determine risk level based on action type and scope"""
        high_risk_types = [
            ActionType.DROP_COURSE, ActionType.SUGGEST_GRADE, 
            ActionType.SEND_WARNING, ActionType.APPROVE_REQUEST
        ]
        
        if action_type in high_risk_types:
            if affected_count > 10:
                return RiskLevel.CRITICAL
            return RiskLevel.HIGH
        
        if affected_count > 50:
            return RiskLevel.HIGH
        elif affected_count > 10:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW
