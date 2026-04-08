"""
Goal Model for AI Agent System
Tracks user goals with auto-progress monitoring
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
import enum

from app.database import Base


class GoalType(str, enum.Enum):
    """Types of goals users can set"""
    GRADUATION = "graduation"  # Graduate on time
    GPA_TARGET = "gpa_target"  # Achieve target GPA
    SKILL = "skill"  # Learn specific skill
    CAREER = "career"  # Career-related goal
    COURSE = "course"  # Complete specific course
    CREDIT = "credit"  # Complete credit requirements
    CUSTOM = "custom"  # Custom goal


class GoalStatus(str, enum.Enum):
    """Goal lifecycle states"""
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Goal(Base):
    """
    Goal model for tracking user objectives
    Supports automatic progress tracking by the agent
    """
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True, index=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), index=True)
    
    # Goal definition
    title = Column(String(255), nullable=False)
    description = Column(Text)
    goal_type = Column(SQLEnum(GoalType), default=GoalType.CUSTOM, nullable=False)
    
    # Target and progress
    target_value = Column(JSON)  # e.g., {"gpa": 8.5}, {"credits": 130}
    current_value = Column(JSON)  # Current state
    progress = Column(Float, default=0.0)  # 0-100 percentage
    milestones = Column(JSON, default=list)  # List of milestones
    
    # Status
    status = Column(SQLEnum(GoalStatus), default=GoalStatus.ACTIVE, nullable=False)
    priority = Column(Integer, default=0)  # Higher = more important
    
    # Tracking
    auto_track = Column(Boolean, default=True)  # Agent auto-updates progress
    track_frequency = Column(String(50), default="daily")  # daily, weekly, on_change
    last_tracked_at = Column(DateTime)
    
    # Timing
    deadline = Column(DateTime)
    reminder_enabled = Column(Boolean, default=True)
    reminder_frequency = Column(String(50), default="weekly")
    
    # Metadata
    tags = Column(JSON, default=list)
    extra_data = Column(JSON)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", backref="goals")
    student = relationship("Student", backref="goals")

    def __repr__(self):
        return f"<Goal {self.id}: {self.title} - {self.status.value}>"

    def to_dict(self, include_user=False):
        """Convert to dictionary"""
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "student_id": self.student_id,
            "title": self.title,
            "description": self.description,
            "goal_type": self.goal_type.value if self.goal_type else None,
            "target_value": self.target_value,
            "current_value": self.current_value,
            "progress": self.progress,
            "milestones": self.milestones,
            "status": self.status.value if self.status else None,
            "priority": self.priority,
            "auto_track": self.auto_track,
            "track_frequency": self.track_frequency,
            "last_tracked_at": self.last_tracked_at.isoformat() if self.last_tracked_at else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "reminder_enabled": self.reminder_enabled,
            "reminder_frequency": self.reminder_frequency,
            "tags": self.tags,
            "extra_data": self.extra_data,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
        if include_user and self.user:
            data["user"] = {
                "id": self.user.id,
                "full_name": self.user.full_name,
            }
        return data

    def update_progress(self, new_progress: float, new_value: dict = None):
        """Update goal progress"""
        self.progress = min(100.0, max(0.0, new_progress))
        if new_value:
            self.current_value = new_value
        self.last_tracked_at = datetime.utcnow()
        
        # Auto-complete if 100%
        if self.progress >= 100.0 and self.status == GoalStatus.ACTIVE:
            self.status = GoalStatus.COMPLETED
            self.completed_at = datetime.utcnow()

    def add_milestone(self, title: str, target: float, achieved: bool = False):
        """Add a milestone to the goal"""
        if self.milestones is None:
            self.milestones = []
        
        self.milestones.append({
            "title": title,
            "target": target,
            "achieved": achieved,
            "achieved_at": datetime.utcnow().isoformat() if achieved else None
        })

    def check_milestone_completion(self):
        """Check and update milestone completion based on progress"""
        if not self.milestones:
            return
        
        for milestone in self.milestones:
            if not milestone.get("achieved") and self.progress >= milestone.get("target", 100):
                milestone["achieved"] = True
                milestone["achieved_at"] = datetime.utcnow().isoformat()
