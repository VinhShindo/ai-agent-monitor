"""
Goal Service
Handles CRUD operations and tracking for user goals
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

from app.models.goal import Goal, GoalType, GoalStatus


class GoalService:
    """Service for managing user goals"""

    def __init__(self, db: Session):
        self.db = db

    def create_goal(
        self,
        user_id: int,
        title: str,
        goal_type: GoalType = GoalType.CUSTOM,
        description: str = None,
        target_value: Dict = None,
        deadline: datetime = None,
        student_id: int = None,
        auto_track: bool = True,
        priority: int = 0,
        tags: List[str] = None,
    ) -> Goal:
        """Create a new goal"""
        goal = Goal(
            user_id=user_id,
            student_id=student_id,
            title=title,
            description=description,
            goal_type=goal_type,
            target_value=target_value,
            current_value={},
            progress=0.0,
            milestones=[],
            status=GoalStatus.ACTIVE,
            priority=priority,
            auto_track=auto_track,
            deadline=deadline,
            tags=tags or [],
        )
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def get_goal(self, goal_id: int) -> Optional[Goal]:
        """Get a goal by ID"""
        return self.db.query(Goal).filter(Goal.id == goal_id).first()

    def get_user_goals(
        self,
        user_id: int,
        status: Optional[GoalStatus] = None,
        goal_type: Optional[GoalType] = None,
        include_completed: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Goal]:
        """Get goals for a user"""
        query = self.db.query(Goal).filter(Goal.user_id == user_id)

        if status:
            query = query.filter(Goal.status == status)
        elif not include_completed:
            query = query.filter(Goal.status.in_([GoalStatus.ACTIVE, GoalStatus.PAUSED]))

        if goal_type:
            query = query.filter(Goal.goal_type == goal_type)

        return (
            query.order_by(Goal.priority.desc(), Goal.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_active_goals(self, user_id: int) -> List[Goal]:
        """Get only active goals for a user"""
        return self.get_user_goals(user_id, status=GoalStatus.ACTIVE)

    def update_goal(
        self,
        goal_id: int,
        title: str = None,
        description: str = None,
        target_value: Dict = None,
        deadline: datetime = None,
        priority: int = None,
        tags: List[str] = None,
        auto_track: bool = None,
    ) -> Optional[Goal]:
        """Update a goal"""
        goal = self.get_goal(goal_id)
        if not goal:
            return None

        if title is not None:
            goal.title = title
        if description is not None:
            goal.description = description
        if target_value is not None:
            goal.target_value = target_value
        if deadline is not None:
            goal.deadline = deadline
        if priority is not None:
            goal.priority = priority
        if tags is not None:
            goal.tags = tags
        if auto_track is not None:
            goal.auto_track = auto_track

        self.db.commit()
        self.db.refresh(goal)
        return goal

    def update_progress(
        self,
        goal_id: int,
        progress: float,
        current_value: Dict = None,
    ) -> Optional[Goal]:
        """Update goal progress"""
        goal = self.get_goal(goal_id)
        if not goal:
            return None

        goal.update_progress(progress, current_value)
        goal.check_milestone_completion()
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def add_milestone(
        self,
        goal_id: int,
        title: str,
        target: float,
    ) -> Optional[Goal]:
        """Add a milestone to a goal"""
        goal = self.get_goal(goal_id)
        if not goal:
            return None

        goal.add_milestone(title, target)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def change_status(
        self,
        goal_id: int,
        status: GoalStatus,
    ) -> Optional[Goal]:
        """Change goal status"""
        goal = self.get_goal(goal_id)
        if not goal:
            return None

        goal.status = status
        if status == GoalStatus.COMPLETED:
            goal.progress = 100.0
            goal.completed_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(goal)
        return goal

    def pause_goal(self, goal_id: int) -> Optional[Goal]:
        """Pause a goal"""
        return self.change_status(goal_id, GoalStatus.PAUSED)

    def resume_goal(self, goal_id: int) -> Optional[Goal]:
        """Resume a paused goal"""
        return self.change_status(goal_id, GoalStatus.ACTIVE)

    def complete_goal(self, goal_id: int) -> Optional[Goal]:
        """Mark goal as completed"""
        return self.change_status(goal_id, GoalStatus.COMPLETED)

    def cancel_goal(self, goal_id: int) -> Optional[Goal]:
        """Cancel a goal"""
        return self.change_status(goal_id, GoalStatus.CANCELLED)

    def delete_goal(self, goal_id: int) -> bool:
        """Delete a goal"""
        goal = self.get_goal(goal_id)
        if not goal:
            return False

        self.db.delete(goal)
        self.db.commit()
        return True

    def get_goals_needing_tracking(self) -> List[Goal]:
        """Get goals that need auto-tracking update"""
        now = datetime.utcnow()
        yesterday = now - timedelta(days=1)
        last_week = now - timedelta(days=7)

        return (
            self.db.query(Goal)
            .filter(
                Goal.status == GoalStatus.ACTIVE,
                Goal.auto_track == True,
                or_(
                    # Daily tracking - not tracked today
                    and_(
                        Goal.track_frequency == "daily",
                        or_(Goal.last_tracked_at == None, Goal.last_tracked_at < yesterday),
                    ),
                    # Weekly tracking - not tracked this week
                    and_(
                        Goal.track_frequency == "weekly",
                        or_(Goal.last_tracked_at == None, Goal.last_tracked_at < last_week),
                    ),
                ),
            )
            .all()
        )

    def get_goals_with_approaching_deadline(
        self, days_ahead: int = 7
    ) -> List[Goal]:
        """Get active goals with deadlines approaching"""
        now = datetime.utcnow()
        deadline_threshold = now + timedelta(days=days_ahead)

        return (
            self.db.query(Goal)
            .filter(
                Goal.status == GoalStatus.ACTIVE,
                Goal.deadline != None,
                Goal.deadline <= deadline_threshold,
                Goal.deadline > now,
            )
            .order_by(Goal.deadline.asc())
            .all()
        )

    def get_student_goals_summary(self, student_id: int) -> Dict[str, Any]:
        """Get a summary of goals for a student"""
        goals = (
            self.db.query(Goal)
            .filter(Goal.student_id == student_id)
            .all()
        )

        return {
            "total": len(goals),
            "active": sum(1 for g in goals if g.status == GoalStatus.ACTIVE),
            "completed": sum(1 for g in goals if g.status == GoalStatus.COMPLETED),
            "failed": sum(1 for g in goals if g.status == GoalStatus.FAILED),
            "average_progress": (
                sum(g.progress for g in goals) / len(goals) if goals else 0
            ),
            "by_type": {
                t.value: sum(1 for g in goals if g.goal_type == t)
                for t in GoalType
            },
        }
