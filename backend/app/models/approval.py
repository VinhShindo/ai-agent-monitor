"""
Approval Request Model for Governance System
Implements human-in-the-loop approval workflow
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum, JSON, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.database import Base


class ApprovalStatus(str, enum.Enum):
    """Approval request states"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ApprovalType(str, enum.Enum):
    """Types of approvals needed"""
    AGENT_ACTION = "agent_action"  # General agent action approval
    ENROLLMENT_CHANGE = "enrollment_change"  # Register/drop courses
    GRADE_CHANGE = "grade_change"  # Modify grades
    WARNING_SEND = "warning_send"  # Send serious warning
    DOCUMENT_ISSUE = "document_issue"  # Issue official documents
    SCHEDULE_CHANGE = "schedule_change"  # Schedule modifications
    POLICY_EXCEPTION = "policy_exception"  # Exception to policy
    BULK_OPERATION = "bulk_operation"  # Bulk actions
    OTHER = "other"


class ApprovalRequest(Base):
    """
    Approval Request model for human-in-the-loop governance
    """
    __tablename__ = "approval_requests"

    id = Column(Integer, primary_key=True, index=True)
    
    # Request identification
    approval_type = Column(SQLEnum(ApprovalType), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Status
    status = Column(SQLEnum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False, index=True)
    
    # Requester (usually agent)
    requester_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    requester_type = Column(String(50), default="agent")  # "agent" or "user"
    
    # Approver
    approver_id = Column(Integer, ForeignKey("users.id"), index=True)  # Who should approve
    approved_by_id = Column(Integer, ForeignKey("users.id"))  # Who actually approved
    
    # Target
    target_user_id = Column(Integer, ForeignKey("users.id"), index=True)  # Affected user
    target_student_id = Column(Integer, ForeignKey("students.id"), index=True)  # Affected student
    
    # Action details
    action_type = Column(String(100), nullable=False)  # e.g., "register_course", "send_warning"
    action_payload = Column(JSON, nullable=False)  # Action parameters
    action_impact = Column(Text)  # Description of impact/consequences
    
    # Context
    context_data = Column(JSON)  # Supporting context
    reason = Column(Text)  # Why this action is needed
    risks = Column(JSON)  # Identified risks
    alternatives = Column(JSON)  # Alternative options considered
    
    # Decision
    decision_notes = Column(Text)  # Approver's notes
    rejection_reason = Column(Text)  # Why rejected
    conditions = Column(JSON)  # Conditional approval conditions
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    reviewed_at = Column(DateTime)  # When decision was made
    expires_at = Column(DateTime)  # Approval expires if not reviewed
    
    # Priority
    priority = Column(String(20), default="medium")  # low, medium, high, critical
    urgent = Column(Boolean, default=False)
    
    # Execution
    executed = Column(Boolean, default=False)  # Has the approved action been executed?
    execution_result = Column(JSON)  # Result of execution
    executed_at = Column(DateTime)  # When executed
    
    # Extra data
    extra_data = Column(JSON)  # Additional flexible data (renamed from metadata)
    tags = Column(JSON, default=list)
    
    # Relationships
    requester = relationship("User", foreign_keys=[requester_id], backref="requested_approvals")
    approver = relationship("User", foreign_keys=[approver_id], backref="pending_approvals")
    approved_by = relationship("User", foreign_keys=[approved_by_id], backref="approved_requests")
    target_user = relationship("User", foreign_keys=[target_user_id], backref="approval_requests")
    target_student = relationship("Student", backref="approval_requests")

    def __repr__(self):
        return f"<ApprovalRequest {self.id}: {self.approval_type.value} - {self.status.value}>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "approval_type": self.approval_type.value,
            "title": self.title,
            "description": self.description,
            "status": self.status.value,
            "requester_id": self.requester_id,
            "requester_type": self.requester_type,
            "approver_id": self.approver_id,
            "approved_by_id": self.approved_by_id,
            "target_user_id": self.target_user_id,
            "target_student_id": self.target_student_id,
            "action_type": self.action_type,
            "action_payload": self.action_payload,
            "action_impact": self.action_impact,
            "context_data": self.context_data,
            "reason": self.reason,
            "risks": self.risks,
            "alternatives": self.alternatives,
            "decision_notes": self.decision_notes,
            "rejection_reason": self.rejection_reason,
            "conditions": self.conditions,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "priority": self.priority,
            "urgent": self.urgent,
            "executed": self.executed,
            "execution_result": self.execution_result,
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
            "extra_data": self.extra_data,
            "tags": self.tags
        }

    def can_transition_to(self, new_status: ApprovalStatus) -> bool:
        """Check if status transition is valid"""
        valid_transitions = {
            ApprovalStatus.PENDING: [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.CANCELLED],
            ApprovalStatus.APPROVED: [ApprovalStatus.CANCELLED],  # Can cancel before execution
            ApprovalStatus.REJECTED: [],
            ApprovalStatus.CANCELLED: []
        }
        return new_status in valid_transitions.get(self.status, [])

    def is_expired(self) -> bool:
        """Check if approval request has expired"""
        if self.expires_at and self.status == ApprovalStatus.PENDING:
            return datetime.utcnow() > self.expires_at
        return False
