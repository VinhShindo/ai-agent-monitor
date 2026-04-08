"""
Agent Plan Model
Tracks multi-step plans with visual progress and what-if simulation
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
import enum

from app.database import Base


class PlanType(str, enum.Enum):
    """Types of plans"""
    REGISTRATION = "registration"  # Course registration plan
    STUDY = "study"  # Study/learning plan
    RECOVERY = "recovery"  # Academic recovery plan
    INTERVENTION = "intervention"  # Intervention plan
    COURSE_SETUP = "course_setup"  # Course setup plan
    GRADING = "grading"  # Grading plan
    MEETING = "meeting"  # Meeting preparation plan
    CUSTOM = "custom"  # Custom plan


class PlanStatus(str, enum.Enum):
    """Plan lifecycle states"""
    DRAFT = "draft"  # Being created
    ACTIVE = "active"  # Currently executing
    PAUSED = "paused"  # Temporarily paused
    COMPLETED = "completed"  # Successfully completed
    FAILED = "failed"  # Failed to complete
    CANCELLED = "cancelled"  # Cancelled by user


class StepStatus(str, enum.Enum):
    """Individual step states"""
    PENDING = "pending"  # Not started
    RUNNING = "running"  # Currently executing
    DONE = "done"  # Completed successfully
    BLOCKED = "blocked"  # Blocked by something
    SKIPPED = "skipped"  # Skipped
    FAILED = "failed"  # Failed


class AgentPlan(Base):
    """
    Agent Plan model for multi-step task execution
    Supports visual tracking and what-if simulation
    """
    __tablename__ = "agent_plans"

    id = Column(Integer, primary_key=True, index=True)
    
    # User and task relationship
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), index=True)
    conversation_id = Column(Integer, index=True)  # Related chat conversation
    
    # Plan identification
    plan_type = Column(SQLEnum(PlanType), default=PlanType.CUSTOM, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Steps (JSON array of step objects)
    # Each step: {id, title, description, status, action_type, action_payload, 
    #             evidence, reason, started_at, completed_at}
    steps = Column(JSON, nullable=False, default=list)
    current_step = Column(Integer, default=0)
    total_steps = Column(Integer, default=0)
    
    # Status
    status = Column(SQLEnum(PlanStatus), default=PlanStatus.DRAFT, nullable=False)
    progress = Column(Integer, default=0)  # 0-100 percentage
    
    # What-if simulation
    what_if_params = Column(JSON)  # Parameters used for simulation
    is_simulation = Column(Boolean, default=False)  # Is this a simulated plan?
    parent_plan_id = Column(Integer, ForeignKey("agent_plans.id"))  # Original plan if simulation
    
    # Context
    context_data = Column(JSON)  # Context used to create plan
    goal_id = Column(Integer, ForeignKey("goals.id"))  # Related goal
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    estimated_duration = Column(Integer)  # In minutes
    
    # Extra
    tags = Column(JSON, default=list)
    extra_data = Column(JSON)
    
    # Relationships
    user = relationship("User", backref="agent_plans")
    task = relationship("Task", backref="agent_plans")
    goal = relationship("Goal", backref="plans")
    parent_plan = relationship("AgentPlan", remote_side=[id], backref="simulations")

    def __repr__(self):
        return f"<AgentPlan {self.id}: {self.title} - {self.status.value}>"

    def to_dict(self, include_steps=True):
        """Convert to dictionary"""
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "task_id": self.task_id,
            "conversation_id": self.conversation_id,
            "plan_type": self.plan_type.value if self.plan_type else None,
            "title": self.title,
            "description": self.description,
            "current_step": self.current_step,
            "total_steps": self.total_steps,
            "status": self.status.value if self.status else None,
            "progress": self.progress,
            "is_simulation": self.is_simulation,
            "parent_plan_id": self.parent_plan_id,
            "what_if_params": self.what_if_params,
            "context_data": self.context_data,
            "goal_id": self.goal_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "estimated_duration": self.estimated_duration,
            "tags": self.tags,
            "extra_data": self.extra_data,
        }
        if include_steps:
            data["steps"] = self.steps
        return data

    def add_step(self, title: str, description: str = None, action_type: str = None,
                 action_payload: dict = None):
        """Add a step to the plan"""
        if self.steps is None:
            self.steps = []
        
        step_id = len(self.steps) + 1
        step = {
            "id": step_id,
            "title": title,
            "description": description,
            "status": StepStatus.PENDING.value,
            "action_type": action_type,
            "action_payload": action_payload,
            "evidence": [],
            "reason": None,
            "started_at": None,
            "completed_at": None,
        }
        self.steps.append(step)
        self.total_steps = len(self.steps)
        return step

    def update_step_status(self, step_index: int, status: StepStatus, reason: str = None):
        """Update a step's status"""
        if 0 <= step_index < len(self.steps):
            self.steps[step_index]["status"] = status.value
            self.steps[step_index]["reason"] = reason
            
            if status == StepStatus.RUNNING:
                self.steps[step_index]["started_at"] = datetime.utcnow().isoformat()
            elif status in [StepStatus.DONE, StepStatus.SKIPPED, StepStatus.FAILED]:
                self.steps[step_index]["completed_at"] = datetime.utcnow().isoformat()
            
            self._update_progress()

    def _update_progress(self):
        """Update overall progress based on steps"""
        if not self.steps:
            self.progress = 0
            return
        
        completed = sum(1 for s in self.steps 
                       if s["status"] in [StepStatus.DONE.value, StepStatus.SKIPPED.value])
        self.progress = int((completed / len(self.steps)) * 100)
        
        # Update current step
        for i, step in enumerate(self.steps):
            if step["status"] in [StepStatus.PENDING.value, StepStatus.RUNNING.value, StepStatus.BLOCKED.value]:
                self.current_step = i
                break
        else:
            self.current_step = len(self.steps)

    def start(self):
        """Start executing the plan"""
        self.status = PlanStatus.ACTIVE
        self.started_at = datetime.utcnow()
        if self.steps and self.steps[0]["status"] == StepStatus.PENDING.value:
            self.update_step_status(0, StepStatus.RUNNING)

    def complete(self, success: bool = True):
        """Mark plan as completed"""
        self.status = PlanStatus.COMPLETED if success else PlanStatus.FAILED
        self.completed_at = datetime.utcnow()
        self.progress = 100

    def cancel(self):
        """Cancel the plan"""
        self.status = PlanStatus.CANCELLED
        # Mark remaining pending steps as skipped
        for i, step in enumerate(self.steps):
            if step["status"] == StepStatus.PENDING.value:
                self.update_step_status(i, StepStatus.SKIPPED, "Plan cancelled")

    def create_simulation(self, what_if_params: dict) -> "AgentPlan":
        """Create a simulation copy with different parameters"""
        sim = AgentPlan(
            user_id=self.user_id,
            task_id=self.task_id,
            conversation_id=self.conversation_id,
            plan_type=self.plan_type,
            title=f"[Simulation] {self.title}",
            description=self.description,
            steps=[{**s, "status": StepStatus.PENDING.value} for s in self.steps],
            total_steps=self.total_steps,
            status=PlanStatus.DRAFT,
            what_if_params=what_if_params,
            is_simulation=True,
            parent_plan_id=self.id,
            context_data=self.context_data,
            goal_id=self.goal_id,
        )
        return sim
