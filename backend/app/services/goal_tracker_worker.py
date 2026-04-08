"""
Goal Tracker Worker - Autonomous Goal Monitoring System
Automatically tracks goal progress and suggests actions
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, func

from app.database import SessionLocal
from app.models.goal import Goal, GoalType, GoalStatus
from app.models.student import Student, Grade, Enrollment
from app.models.academic import Course, Term
from app.services.goal_service import GoalService
from app.services.action_service import ActionService
from app.models.agent_action import ActionType, RiskLevel

logger = logging.getLogger(__name__)


class GoalTrackerWorker:
    """
    Autonomous goal tracking worker that:
    1. Monitors active goals with auto_track=True
    2. Queries relevant data to calculate progress
    3. Updates goal progress automatically
    4. Detects obstacles and risks
    5. Suggests proactive actions
    """

    def __init__(self):
        self.is_running = False
        self.poll_interval = 21600  # 6 hours in seconds
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        """Start the goal tracker worker loop"""
        if self.is_running:
            logger.warning("GoalTrackerWorker already running")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("🎯 GoalTrackerWorker started - checking goals every %d seconds (%.1f hours)", 
                    self.poll_interval, self.poll_interval / 3600)

    async def stop(self):
        """Stop the goal tracker worker"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 GoalTrackerWorker stopped")

    async def _run_loop(self):
        """Main loop: periodically track all auto-tracked goals"""
        while self.is_running:
            try:
                await self._track_all_goals()
            except Exception as e:
                logger.error(f"GoalTrackerWorker loop error: {e}")
                import traceback
                traceback.print_exc()
            
            await asyncio.sleep(self.poll_interval)

    async def _track_all_goals(self):
        """Track all active goals that need tracking"""
        db: Session = SessionLocal()
        try:
            # Get all active goals with auto_track enabled
            goals = db.query(Goal).filter(
                Goal.status == GoalStatus.ACTIVE,
                Goal.auto_track == True
            ).all()

            if not goals:
                logger.debug("No active auto-tracked goals found")
                return

            logger.info(f"📊 Tracking {len(goals)} active goals...")

            tracked_count = 0
            action_count = 0

            for goal in goals:
                try:
                    # Check if goal needs tracking based on frequency
                    if not self._should_track_now(goal):
                        continue

                    # Track the goal
                    progress_change = await self._track_goal(db, goal)
                    tracked_count += 1

                    # Detect and suggest actions if needed
                    actions_suggested = await self._detect_and_suggest_actions(db, goal, progress_change)
                    action_count += actions_suggested

                except Exception as e:
                    logger.error(f"Error tracking goal {goal.id} '{goal.title}': {e}")

            logger.info(f"✅ GoalTracker: Tracked {tracked_count} goals, suggested {action_count} actions")

        finally:
            db.close()

    def _should_track_now(self, goal: Goal) -> bool:
        """Check if goal should be tracked now based on track_frequency"""
        if not goal.last_tracked_at:
            return True  # Never tracked, do it now

        now = datetime.utcnow()
        time_since_last = now - goal.last_tracked_at

        frequency_map = {
            "hourly": timedelta(hours=1),
            "daily": timedelta(days=1),
            "weekly": timedelta(weeks=1),
            "on_change": timedelta(days=1),  # Default to daily for on_change
        }

        threshold = frequency_map.get(goal.track_frequency, timedelta(days=1))
        return time_since_last >= threshold

    async def _track_goal(self, db: Session, goal: Goal) -> Dict[str, Any]:
        """
        Track a single goal: query data, calculate progress, update
        Returns: Dict with progress_change info
        """
        logger.info(f"🎯 Tracking goal #{goal.id}: {goal.title} (type: {goal.goal_type.value})")

        old_progress = goal.progress
        old_value = goal.current_value or {}

        # Route to appropriate tracker based on goal type
        try:
            if goal.goal_type == GoalType.GPA_TARGET:
                new_value, new_progress = await self._track_gpa_goal(db, goal)
            elif goal.goal_type == GoalType.CREDIT:
                new_value, new_progress = await self._track_credit_goal(db, goal)
            elif goal.goal_type == GoalType.GRADUATION:
                new_value, new_progress = await self._track_graduation_goal(db, goal)
            elif goal.goal_type == GoalType.COURSE:
                new_value, new_progress = await self._track_course_goal(db, goal)
            else:
                # Custom goals: cannot auto-track
                logger.debug(f"Goal {goal.id} is custom type, skipping auto-track")
                return {"progress_change": 0, "value_change": {}}

            # Update goal progress
            goal_service = GoalService(db)
            goal_service.update_progress(goal.id, new_progress, new_value)

            progress_change = new_progress - old_progress
            logger.info(f"  ✅ Goal {goal.id} progress: {old_progress:.1f}% → {new_progress:.1f}% ({progress_change:+.1f}%)")

            return {
                "progress_change": progress_change,
                "old_progress": old_progress,
                "new_progress": new_progress,
                "old_value": old_value,
                "new_value": new_value,
            }

        except Exception as e:
            logger.error(f"Error tracking goal {goal.id}: {e}")
            return {"progress_change": 0, "value_change": {}}

    async def _track_gpa_goal(self, db: Session, goal: Goal) -> tuple:
        """Track GPA_TARGET goal"""
        target_gpa = goal.target_value.get("gpa", 8.0) if goal.target_value else 8.0

        # Get student
        student = db.query(Student).filter(Student.id == goal.student_id).first()
        if not student:
            return {}, 0.0

        # Calculate current GPA from grades
        from app.models.academic import CourseSection
        grades = db.query(Grade).join(Enrollment).join(
            CourseSection, Enrollment.section_id == CourseSection.id
        ).join(Course, CourseSection.course_id == Course.id).filter(
            Grade.student_id == student.id,
            Grade.total_score_10.isnot(None)
        ).all()

        if not grades:
            return {"current_gpa": 0, "target_gpa": target_gpa}, 0.0

        total_points = sum(g.total_score_10 * g.enrollment.section.course.credits for g in grades)
        total_credits = sum(g.enrollment.section.course.credits for g in grades)

        current_gpa = total_points / total_credits if total_credits > 0 else 0

        # Calculate progress: current / target * 100
        progress = (current_gpa / target_gpa * 100) if target_gpa > 0 else 0
        progress = min(100.0, max(0.0, progress))

        new_value = {
            "current_gpa": round(current_gpa, 2),
            "target_gpa": target_gpa,
            "total_credits": total_credits,
            "courses_completed": len(grades)
        }

        return new_value, progress

    async def _track_credit_goal(self, db: Session, goal: Goal) -> tuple:
        """Track CREDIT goal"""
        target_credits = goal.target_value.get("credits", 130) if goal.target_value else 130

        # Get student
        student = db.query(Student).filter(Student.id == goal.student_id).first()
        if not student:
            return {}, 0.0

        # Calculate completed credits
        from app.models.academic import CourseSection
        completed_credits = db.query(func.sum(Course.credits)).join(
            CourseSection, Course.id == CourseSection.course_id
        ).join(
            Enrollment, CourseSection.id == Enrollment.section_id
        ).join(Grade).filter(
            Grade.student_id == student.id,
            Grade.total_score_10 >= 4.0  # Pass grade
        ).scalar() or 0

        # Calculate progress
        progress = (completed_credits / target_credits * 100) if target_credits > 0 else 0
        progress = min(100.0, max(0.0, progress))

        new_value = {
            "completed_credits": completed_credits,
            "target_credits": target_credits,
            "remaining_credits": target_credits - completed_credits
        }

        return new_value, progress

    async def _track_graduation_goal(self, db: Session, goal: Goal) -> tuple:
        """Track GRADUATION goal"""
        # Similar to credit goal but with more conditions
        student = db.query(Student).filter(Student.id == goal.student_id).first()
        if not student:
            return {}, 0.0

        # Check graduation requirements
        # 1. Credits completed
        from app.models.academic import CourseSection
        completed_credits = db.query(func.sum(Course.credits)).join(
            CourseSection, Course.id == CourseSection.course_id
        ).join(
            Enrollment, CourseSection.id == Enrollment.section_id
        ).join(Grade).filter(
            Grade.student_id == student.id,
            Grade.total_score_10 >= 4.0
        ).scalar() or 0

        # 2. GPA requirement (e.g., >= 5.0)
        grades = db.query(Grade).join(Enrollment).join(
            CourseSection, Enrollment.section_id == CourseSection.id
        ).join(Course, CourseSection.course_id == Course.id).filter(
            Grade.student_id == student.id,
            Grade.total_score_10.isnot(None)
        ).all()

        total_points = sum(g.total_score_10 * g.enrollment.section.course.credits for g in grades)
        total_credits_for_gpa = sum(g.enrollment.section.course.credits for g in grades)
        current_gpa = total_points / total_credits_for_gpa if total_credits_for_gpa > 0 else 0

        # Simple progress calculation: weighted average
        credit_progress = min(100, (completed_credits / 130) * 100)  # Assume 130 credits needed
        gpa_progress = min(100, (current_gpa / 5.0) * 100) if current_gpa >= 5.0 else (current_gpa / 5.0) * 50

        progress = (credit_progress * 0.7 + gpa_progress * 0.3)  # Weight credits more

        new_value = {
            "completed_credits": completed_credits,
            "current_gpa": round(current_gpa, 2),
            "credit_progress": round(credit_progress, 1),
            "gpa_progress": round(gpa_progress, 1)
        }

        return new_value, progress

    async def _track_course_goal(self, db: Session, goal: Goal) -> tuple:
        """Track COURSE goal (completing specific course)"""
        target_course_id = goal.target_value.get("course_id") if goal.target_value else None
        if not target_course_id:
            return {}, 0.0

        # Check if student completed the course
        from app.models.academic import CourseSection
        grade = db.query(Grade).join(Enrollment).join(
            CourseSection, Enrollment.section_id == CourseSection.id
        ).filter(
            Grade.student_id == goal.student_id,
            CourseSection.course_id == target_course_id,
            Grade.total_score_10.isnot(None)
        ).first()

        if grade and grade.total_score_10 >= 4.0:
            # Course completed
            progress = 100.0
            new_value = {
                "course_id": target_course_id,
                "completed": True,
                "grade": grade.total_score_10,
                "completed_at": grade.updated_at.isoformat() if grade.updated_at else None
            }
        elif grade:
            # Enrolled but not passed yet
            progress = 50.0
            new_value = {
                "course_id": target_course_id,
                "completed": False,
                "in_progress": True,
                "current_grade": grade.final_grade
            }
        else:
            # Not enrolled yet
            progress = 0.0
            new_value = {
                "course_id": target_course_id,
                "completed": False,
                "enrolled": False
            }

        return new_value, progress

    async def _detect_and_suggest_actions(self, db: Session, goal: Goal, progress_change: Dict) -> int:
        """
        Detect obstacles/opportunities and suggest actions
        Returns: number of actions suggested
        """
        action_service = ActionService(db)
        actions_suggested = 0

        try:
            # 1. Detect declining progress
            if progress_change.get("progress_change", 0) < -5:  # Dropped by 5%+
                logger.warning(f"  ⚠️ Goal {goal.id} progress declining: {progress_change['progress_change']:+.1f}%")
                
                # Suggest meeting advisor
                action = action_service.create_action(
                    user_id=goal.user_id,
                    action_type=ActionType.SCHEDULE_MEETING,
                    title=f"Meet advisor to discuss declining progress on '{goal.title}'",
                    description=f"Your progress on goal '{goal.title}' has decreased by {abs(progress_change['progress_change']):.1f}%. Consider meeting with your advisor.",
                    payload={
                        "goal_id": goal.id,
                        "meeting_type": "advisor",
                        "reason": "declining_goal_progress"
                    },
                    affected_count=1,
                    created_by_agent="GoalTrackerWorker"
                )
                actions_suggested += 1

            # 2. Detect deadline approaching with low progress
            if goal.deadline:
                days_remaining = (goal.deadline - datetime.utcnow()).days
                if 0 < days_remaining <= 7 and goal.progress < 70:
                    logger.warning(f"  ⚠️ Goal {goal.id} deadline in {days_remaining} days, only {goal.progress:.0f}% complete")
                    
                    action = action_service.create_action(
                        user_id=goal.user_id,
                        action_type=ActionType.SEND_REMINDER,
                        title=f"Urgent: '{goal.title}' deadline in {days_remaining} days",
                        description=f"Goal '{goal.title}' is due in {days_remaining} days but only {goal.progress:.0f}% complete. Take action now!",
                        payload={
                            "goal_id": goal.id,
                            "days_remaining": days_remaining,
                            "current_progress": goal.progress
                        },
                        affected_count=1,
                        created_by_agent="GoalTrackerWorker"
                    )
                    actions_suggested += 1

            # 3. Detect goal completion
            if progress_change.get("new_progress", 0) >= 100 and progress_change.get("old_progress", 0) < 100:
                logger.info(f"  🎉 Goal {goal.id} completed!")
                # Could send congratulations message/email here

            # 4. GPA-specific: Detect low GPA
            if goal.goal_type == GoalType.GPA_TARGET:
                current_gpa = progress_change.get("new_value", {}).get("current_gpa", 0)
                target_gpa = progress_change.get("new_value", {}).get("target_gpa", 8.0)
                
                if current_gpa < 5.0:  # Risk of academic probation
                    action = action_service.create_action(
                        user_id=goal.user_id,
                        action_type=ActionType.CREATE_INTERVENTION,
                        title=f"⚠️ Low GPA alert: Consider academic intervention",
                        description=f"Your current GPA ({current_gpa:.2f}) is below 5.0. Recommend meeting advisor and getting tutoring.",
                        payload={
                            "goal_id": goal.id,
                            "current_gpa": current_gpa,
                            "intervention_type": "academic_support"
                        },
                        affected_count=1,
                        created_by_agent="GoalTrackerWorker"
                    )
                    actions_suggested += 1

        except Exception as e:
            logger.error(f"Error suggesting actions for goal {goal.id}: {e}")

        return actions_suggested


# Global singleton instance
goal_tracker_worker = GoalTrackerWorker()
