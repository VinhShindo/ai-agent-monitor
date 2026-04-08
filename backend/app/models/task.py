"""
Task Model for AI Agent System
Implements task lifecycle management with state machine
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum, JSON, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import enum

from app.database import Base


def _to_utc_iso(dt: datetime | None) -> str | None:
    """Serialize datetimes as explicit UTC ISO-8601 to avoid frontend timezone misinterpretation."""
    if not dt:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class TaskType(str, enum.Enum):
    """Types of tasks the agent can handle"""
    TUVAN_DANGKY = "tuvan_dangky"  # Registration advising
    CANHBAO_VANG = "canhbao_vang"  # Attendance warning
    CANHBAO_HOCVU = "canhbao_hocvu"  # Academic warning
    HEN_GAP_CVHT = "hen_gap_cvht"  # Schedule advisor meeting
    XU_LY_KHIEU_NAI = "xu_ly_khieu_nai"  # Handle complaint
    THONG_BAO_LOP = "thong_bao_lop"  # Class announcement
    NHAC_DEADLINE = "nhac_deadline"  # Deadline reminder
    BAO_CAO_DINH_KY = "bao_cao_dinh_ky"  # Periodic report
    TU_VAN_CHUNG = "tu_van_chung"  # General advising
    KHAC = "khac"  # Other


class TaskStatus(str, enum.Enum):
    """Task lifecycle states"""
    OPEN = "open"
    COLLECTING_CONTEXT = "collecting_context"
    PLANNING = "planning"
    ACTING = "acting"
    WAITING_APPROVAL = "waiting_approval"
    FOLLOW_UP = "follow_up"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(str, enum.Enum):
    """Task priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Task(Base):
    """
    Task model for agent system
    Represents a unit of work with lifecycle management
    """
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    
    # Task identification
    task_type = Column(SQLEnum(TaskType), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Task status
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.OPEN, nullable=False, index=True)
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False)
    
    # Ownership and assignment
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)  # Who created/owns the task
    assignee_id = Column(Integer, ForeignKey("users.id"), index=True)  # Who is assigned (can be agent)
    target_user_id = Column(Integer, ForeignKey("users.id"), index=True)  # Target user (e.g., student being advised)
    
    # Scope
    student_id = Column(Integer, ForeignKey("students.id"), index=True)  # Related student
    cohort_id = Column(Integer, ForeignKey("cohorts.id"), index=True)  # Related cohort/class
    course_id = Column(Integer, ForeignKey("courses.id"), index=True)  # Related course
    
    # Context and planning
    context_package = Column(JSON)  # Collected context data
    plan_data = Column(JSON)  # Generated plan/steps
    checklist = Column(JSON)  # Task checklist items
    
    # Execution tracking
    action_history = Column(JSON, default=list)  # History of actions taken
    tools_used = Column(JSON, default=list)  # Tools/functions used
    agent_notes = Column(Text)  # Agent's internal notes
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    started_at = Column(DateTime)  # When work began
    completed_at = Column(DateTime)  # When completed
    deadline = Column(DateTime, index=True)  # Due date
    
    # Follow-up
    follow_up_date = Column(DateTime)  # When to check back
    follow_up_completed = Column(Boolean, default=False)
    
    # Result
    result = Column(Text)  # Final result/outcome
    success = Column(Boolean)  # Was it successful?
    failure_reason = Column(Text)  # Why it failed
    
    # Approval
    requires_approval = Column(Boolean, default=False)
    approval_id = Column(Integer, ForeignKey("approval_requests.id"))
    
    # Metadata
    extra_data = Column(JSON)  # Additional flexible data (renamed from metadata)
    tags = Column(JSON, default=list)  # Tags for categorization
    
    # Relationships
    owner = relationship("User", foreign_keys=[owner_id], backref="owned_tasks")
    assignee = relationship("User", foreign_keys=[assignee_id], backref="assigned_tasks")
    target_user = relationship("User", foreign_keys=[target_user_id], backref="target_tasks")
    student = relationship("Student", backref="tasks")
    cohort = relationship("Cohort", backref="tasks")
    course = relationship("Course", backref="tasks")
    approval = relationship("ApprovalRequest", backref="task", foreign_keys=[approval_id])

    def __repr__(self):
        return f"<Task {self.id}: {self.task_type.value} - {self.status.value}>"

    def to_dict(self):
        """Convert task to dictionary"""
        return {
            "id": self.id,
            "task_type": self.task_type.value,
            "title": self.title,
            "description": self.description,
            "status": self.status.value,
            "priority": self.priority.value,
            "owner_id": self.owner_id,
            "assignee_id": self.assignee_id,
            "target_user_id": self.target_user_id,
            "student_id": self.student_id,
            "cohort_id": self.cohort_id,
            "course_id": self.course_id,
            "context_package": self.context_package,
            "plan_data": self.plan_data,
            "checklist": self.checklist,
            "action_history": self.action_history,
            "tools_used": self.tools_used,
            "agent_notes": self.agent_notes,
            "created_at": _to_utc_iso(self.created_at),
            "updated_at": _to_utc_iso(self.updated_at),
            "started_at": _to_utc_iso(self.started_at),
            "completed_at": _to_utc_iso(self.completed_at),
            "deadline": _to_utc_iso(self.deadline),
            "follow_up_date": _to_utc_iso(self.follow_up_date),
            "follow_up_completed": self.follow_up_completed,
            "result": self.result,
            "success": self.success,
            "failure_reason": self.failure_reason,
            "requires_approval": self.requires_approval,
            "approval_id": self.approval_id,
            "extra_data": self.extra_data,
            "tags": self.tags
        }

    def can_transition_to(self, new_status: TaskStatus) -> bool:
        """Check if transition to new status is valid"""
        valid_transitions = {
            TaskStatus.OPEN: [TaskStatus.COLLECTING_CONTEXT, TaskStatus.WAITING_APPROVAL, TaskStatus.ACTING, TaskStatus.CANCELLED],
            TaskStatus.COLLECTING_CONTEXT: [TaskStatus.PLANNING, TaskStatus.FAILED, TaskStatus.CANCELLED],
            TaskStatus.PLANNING: [TaskStatus.ACTING, TaskStatus.WAITING_APPROVAL, TaskStatus.FAILED, TaskStatus.CANCELLED],
            TaskStatus.ACTING: [TaskStatus.WAITING_APPROVAL, TaskStatus.FOLLOW_UP, TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED],
            TaskStatus.WAITING_APPROVAL: [TaskStatus.ACTING, TaskStatus.COLLECTING_CONTEXT, TaskStatus.DONE, TaskStatus.CANCELLED],
            TaskStatus.FOLLOW_UP: [TaskStatus.DONE, TaskStatus.ACTING, TaskStatus.FAILED],
            TaskStatus.DONE: [],
            TaskStatus.FAILED: [TaskStatus.OPEN],  # Can retry
            TaskStatus.CANCELLED: []
        }
        return new_status in valid_transitions.get(self.status, [])

    def add_action(self, action: str, details: dict = None):
        """Add action to history"""
        if self.action_history is None:
            self.action_history = []
        
        self.action_history.append({
            "timestamp": _to_utc_iso(datetime.utcnow()),
            "action": action,
            "details": details or {}
        })

    def add_tool_usage(self, tool_name: str, result: dict = None):
        """Track tool usage"""
        if self.tools_used is None:
            self.tools_used = []
        
        self.tools_used.append({
            "timestamp": _to_utc_iso(datetime.utcnow()),
            "tool": tool_name,
            "result": result or {}
        })
