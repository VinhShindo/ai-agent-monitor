"""
Team Management Models
For project-based courses with team assignments
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.database import Base


class TeamStatus(enum.Enum):
    """Team lifecycle status"""
    FORMING = "forming"  # Team being formed
    ACTIVE = "active"  # Team is working on project
    COMPLETED = "completed"  # Project completed
    DISSOLVED = "dissolved"  # Team disbanded


class TeamRole(enum.Enum):
    """Member role in team"""
    LEADER = "leader"  # Team leader
    MEMBER = "member"  # Regular member
    MENTOR = "mentor"  # External mentor/advisor


class ContributionLevel(enum.Enum):
    """Contribution assessment"""
    EXCELLENT = "excellent"  # 90-100%
    GOOD = "good"  # 70-89%
    AVERAGE = "average"  # 50-69%
    POOR = "poor"  # <50%


class Team(Base):
    """
    Team model for project-based courses
    
    Use cases:
    - Đồ án nhóm (project courses)
    - Group assignments
    - Capstone projects
    """
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)  # Team name
    section_id = Column(Integer, ForeignKey("course_sections.id"), nullable=False)  # Which course section
    
    # Team metadata
    description = Column(Text)  # Project description
    status = Column(SQLEnum(TeamStatus), default=TeamStatus.FORMING)
    
    # Project info
    project_title = Column(String(300))  # Project title
    project_description = Column(Text)  # Detailed project description
    github_repo = Column(String(500))  # GitHub repository link
    project_url = Column(String(500))  # Live demo URL
    
    # Capacity
    min_members = Column(Integer, default=3)
    max_members = Column(Integer, default=5)
    
    # Dates
    formed_at = Column(DateTime, default=datetime.utcnow)
    project_start_date = Column(DateTime)
    project_deadline = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Scoring (final project grade)
    final_score = Column(Float)  # 0-100
    instructor_notes = Column(Text)
    
    # Auto-formation metadata
    formation_criteria = Column(Text)  # JSON: skill balance, GPA similarity, etc.
    formed_by = Column(String(20), default="manual")  # manual | agent | system
    
    # Relationships
    section = relationship("CourseSection", back_populates="teams")
    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")
    activities = relationship("TeamActivity", back_populates="team", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Team {self.name} ({self.status.value})>"
    
    @property
    def current_size(self):
        """Current number of members"""
        return len([m for m in self.members if m.left_at is None])
    
    @property
    def is_full(self):
        """Check if team is at max capacity"""
        return self.current_size >= self.max_members
    
    @property
    def needs_members(self):
        """Check if team needs more members"""
        return self.current_size < self.min_members


class TeamMember(Base):
    """
    Team membership records
    Tracks who is in which team and their contribution
    """
    __tablename__ = "team_members"
    
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    
    # Role
    role = Column(SQLEnum(TeamRole), default=TeamRole.MEMBER)
    
    # Membership dates
    joined_at = Column(DateTime, default=datetime.utcnow)
    left_at = Column(DateTime)  # NULL = still in team
    
    # Contribution tracking
    contribution_score = Column(Float)  # 0-100, peer-evaluated
    contribution_level = Column(SQLEnum(ContributionLevel))
    
    # Task completion
    tasks_assigned = Column(Integer, default=0)
    tasks_completed = Column(Integer, default=0)
    
    # Activity metrics
    commits_count = Column(Integer, default=0)  # GitHub commits
    code_lines_added = Column(Integer, default=0)
    meetings_attended = Column(Integer, default=0)
    meetings_total = Column(Integer, default=0)
    
    # Peer feedback
    peer_ratings = Column(Text)  # JSON: ratings from other team members
    strengths = Column(Text)  # What this member does well
    areas_for_improvement = Column(Text)  # What needs work
    
    # Individual grade (may differ from team grade)
    individual_score = Column(Float)  # If instructor adjusts based on contribution
    
    # Relationships
    team = relationship("Team", back_populates="members")
    student = relationship("Student", back_populates="team_memberships")
    
    def __repr__(self):
        return f"<TeamMember student={self.student_id} team={self.team_id} role={self.role.value}>"
    
    @property
    def is_active(self):
        """Check if member is still in team"""
        return self.left_at is None
    
    @property
    def completion_rate(self):
        """Task completion percentage"""
        if self.tasks_assigned == 0:
            return 0
        return (self.tasks_completed / self.tasks_assigned) * 100
    
    @property
    def attendance_rate(self):
        """Meeting attendance percentage"""
        if self.meetings_total == 0:
            return 0
        return (self.meetings_attended / self.meetings_total) * 100


class TeamActivity(Base):
    """
    Team activity log
    Track meetings, milestones, deliverables
    """
    __tablename__ = "team_activities"
    
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    
    # Activity type
    activity_type = Column(String(50))  # meeting | milestone | submission | review
    title = Column(String(300))
    description = Column(Text)
    
    # Timing
    scheduled_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Attendance (for meetings)
    attendees = Column(Text)  # JSON: list of student IDs who attended
    
    # Deliverables (for submissions)
    submission_url = Column(String(500))
    submission_notes = Column(Text)
    
    # Feedback
    instructor_feedback = Column(Text)
    score = Column(Float)  # Score for this deliverable
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(String(50))  # Who logged this activity
    
    # Relationships
    team = relationship("Team", back_populates="activities")
    
    def __repr__(self):
        return f"<TeamActivity {self.activity_type}: {self.title}>"


# Add relationships to existing models
# These should be added to the respective model files:

# In app/models/student.py - add to Student class:
# team_memberships = relationship("TeamMember", back_populates="student")

# In app/models/course.py - add to CourseSection class:
# teams = relationship("Team", back_populates="section")
