"""
Automation Rule Model
Enables autopilot mode with configurable triggers and actions
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
import enum

from app.database import Base


class RuleType(str, enum.Enum):
    """Types of automation rules"""
    CLASS_RULE = "class_rule"  # Rule for a specific class
    PERSONAL_RULE = "personal_rule"  # Personal automation
    SYSTEM_RULE = "system_rule"  # System-wide rule
    DEPARTMENT_RULE = "department_rule"  # Department-level rule


class RuleMode(str, enum.Enum):
    """Automation modes"""
    MANUAL = "manual"  # Only suggest, don't auto-create
    ASSISTED = "assisted"  # Create draft, wait for approval
    AUTOPILOT = "autopilot"  # Auto-execute within limits


class TriggerType(str, enum.Enum):
    """Types of triggers"""
    DEADLINE_APPROACHING = "deadline_approaching"
    GRADE_BELOW_THRESHOLD = "grade_below_threshold"
    ABSENCE_COUNT = "absence_count"
    EXAM_APPROACHING = "exam_approaching"
    ASSIGNMENT_SUBMITTED = "assignment_submitted"
    SCHEDULE_CONFLICT = "schedule_conflict"
    GPA_CHANGE = "gpa_change"
    TIME_BASED = "time_based"  # Cron-like
    EVENT_BASED = "event_based"  # Specific event
    CUSTOM = "custom"


class AutomationRule(Base):
    """
    Automation Rule model for configurable agent behavior
    Supports manual/assisted/autopilot modes
    """
    __tablename__ = "automation_rules"

    id = Column(Integer, primary_key=True, index=True)
    
    # Owner
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Rule definition
    rule_type = Column(SQLEnum(RuleType), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Scope
    course_id = Column(Integer, ForeignKey("courses.id"), index=True)
    cohort_id = Column(Integer, ForeignKey("cohorts.id"), index=True)
    section_id = Column(Integer, index=True)  # Course section
    
    # Trigger configuration
    trigger_type = Column(SQLEnum(TriggerType), nullable=False)
    trigger_condition = Column(JSON, nullable=False)
    # Example: {"event": "deadline_approaching", "days_before": 3}
    
    # Action configuration
    action_type = Column(String(100), nullable=False)
    action_config = Column(JSON, nullable=False)
    # Example: {"action": "send_reminder", "template": "deadline_reminder"}
    
    # Control
    mode = Column(SQLEnum(RuleMode), default=RuleMode.ASSISTED, nullable=False)
    requires_approval = Column(Boolean, default=True)
    allowed_actions = Column(JSON)  # List of allowed action types for autopilot
    
    # Limits
    max_runs_per_day = Column(Integer, default=10)
    max_affected_users = Column(Integer, default=50)
    cooldown_minutes = Column(Integer, default=60)  # Min time between runs
    
    # Status
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=0)  # Higher = runs first
    
    # Statistics
    last_run_at = Column(DateTime)
    last_triggered_at = Column(DateTime)
    run_count = Column(Integer, default=0)
    today_run_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Extra
    tags = Column(JSON, default=list)
    extra_data = Column(JSON)
    
    # Relationships
    owner = relationship("User", backref="automation_rules")
    course = relationship("Course", backref="automation_rules")
    cohort = relationship("Cohort", backref="automation_rules")

    def __repr__(self):
        return f"<AutomationRule {self.id}: {self.name} ({self.mode.value})>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "owner_id": self.owner_id,
            "rule_type": self.rule_type.value if self.rule_type else None,
            "name": self.name,
            "description": self.description,
            "course_id": self.course_id,
            "cohort_id": self.cohort_id,
            "section_id": self.section_id,
            "trigger_type": self.trigger_type.value if self.trigger_type else None,
            "trigger_condition": self.trigger_condition,
            "action_type": self.action_type,
            "action_config": self.action_config,
            "mode": self.mode.value if self.mode else None,
            "requires_approval": self.requires_approval,
            "allowed_actions": self.allowed_actions,
            "max_runs_per_day": self.max_runs_per_day,
            "max_affected_users": self.max_affected_users,
            "cooldown_minutes": self.cooldown_minutes,
            "is_active": self.is_active,
            "priority": self.priority,
            "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
            "last_triggered_at": self.last_triggered_at.isoformat() if self.last_triggered_at else None,
            "run_count": self.run_count,
            "today_run_count": self.today_run_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "tags": self.tags,
            "extra_data": self.extra_data,
        }

    def can_run(self) -> tuple[bool, str]:
        """Check if rule can run now"""
        if not self.is_active:
            return False, "Rule is inactive"
        
        # Check daily limit
        if self.today_run_count >= self.max_runs_per_day:
            return False, "Daily run limit reached"
        
        # Check cooldown
        if self.last_run_at:
            elapsed = (datetime.utcnow() - self.last_run_at).total_seconds() / 60
            if elapsed < self.cooldown_minutes:
                return False, f"Cooldown: {self.cooldown_minutes - int(elapsed)} minutes remaining"
        
        return True, "OK"

    def record_run(self, success: bool = True):
        """Record a rule execution"""
        self.last_run_at = datetime.utcnow()
        self.run_count = (self.run_count or 0) + 1
        self.today_run_count = (self.today_run_count or 0) + 1
        
        if success:
            self.success_count = (self.success_count or 0) + 1
        else:
            self.failure_count = (self.failure_count or 0) + 1

    def reset_daily_count(self):
        """Reset daily run count (should be called at midnight)"""
        self.today_run_count = 0

    def toggle_active(self):
        """Toggle active state"""
        self.is_active = not self.is_active

    def update_mode(self, mode: RuleMode, allowed_actions: list = None):
        """Update automation mode"""
        self.mode = mode
        if mode == RuleMode.AUTOPILOT:
            # Autopilot requires explicit allowed actions
            self.allowed_actions = allowed_actions or []
            self.requires_approval = False
        elif mode == RuleMode.ASSISTED:
            self.requires_approval = True
        else:  # MANUAL
            self.requires_approval = True
            self.allowed_actions = []


class RuleLog(Base):
    """
    Rule Execution Log
    Tracks when rules are triggered and their outcomes
    """
    __tablename__ = "rule_logs"

    id = Column(Integer, primary_key=True, index=True)
    
    # Rule reference
    rule_id = Column(Integer, ForeignKey("automation_rules.id"), nullable=False, index=True)
    
    # Trigger info
    trigger_event = Column(JSON)
    trigger_data = Column(JSON)  # Data that triggered the rule
    
    # Action info
    action_taken = Column(JSON)
    action_id = Column(Integer, ForeignKey("agent_actions.id"))  # If action was created
    
    # Result
    result = Column(String(20), nullable=False)  # success, failed, pending_approval, skipped
    result_detail = Column(Text)
    error_message = Column(Text)
    
    # Impact
    impact_summary = Column(Text)
    affected_user_ids = Column(JSON)
    affected_count = Column(Integer, default=0)
    
    # Timing
    triggered_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime)
    
    # Extra
    extra_data = Column(JSON)
    
    # Relationships
    rule = relationship("AutomationRule", backref="logs")
    action = relationship("AgentAction", backref="rule_logs")

    def __repr__(self):
        return f"<RuleLog {self.id}: Rule {self.rule_id} - {self.result}>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "trigger_event": self.trigger_event,
            "trigger_data": self.trigger_data,
            "action_taken": self.action_taken,
            "action_id": self.action_id,
            "result": self.result,
            "result_detail": self.result_detail,
            "error_message": self.error_message,
            "impact_summary": self.impact_summary,
            "affected_user_ids": self.affected_user_ids,
            "affected_count": self.affected_count,
            "triggered_at": self.triggered_at.isoformat() if self.triggered_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "extra_data": self.extra_data,
        }

    def complete(self, success: bool, detail: str = None, error: str = None):
        """Mark log as completed"""
        self.completed_at = datetime.utcnow()
        self.result = "success" if success else "failed"
        self.result_detail = detail
        self.error_message = error
