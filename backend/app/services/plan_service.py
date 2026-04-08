"""
Plan Service
Handles multi-step plan creation, execution, and tracking
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime
from typing import List, Optional, Dict, Any

from app.models.agent_plan import AgentPlan, PlanType, PlanStatus, StepStatus


class PlanService:
    """Service for managing agent plans"""

    def __init__(self, db: Session):
        self.db = db

    def create_plan(
        self,
        user_id: int,
        title: str,
        plan_type: PlanType = PlanType.CUSTOM,
        description: str = None,
        task_id: int = None,
        conversation_id: int = None,
        goal_id: int = None,
        context_data: Dict = None,
        estimated_duration: int = None,
        tags: List[str] = None,
    ) -> AgentPlan:
        """Create a new plan"""
        plan = AgentPlan(
            user_id=user_id,
            task_id=task_id,
            conversation_id=conversation_id,
            plan_type=plan_type,
            title=title,
            description=description,
            steps=[],
            current_step=0,
            total_steps=0,
            status=PlanStatus.DRAFT,
            progress=0,
            goal_id=goal_id,
            context_data=context_data,
            estimated_duration=estimated_duration,
            tags=tags or [],
        )
        self.db.add(plan)
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def get_plan(self, plan_id: int) -> Optional[AgentPlan]:
        """Get a plan by ID"""
        return self.db.query(AgentPlan).filter(AgentPlan.id == plan_id).first()

    def get_user_plans(
        self,
        user_id: int,
        status: Optional[PlanStatus] = None,
        plan_type: Optional[PlanType] = None,
        include_simulations: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> List[AgentPlan]:
        """Get plans for a user"""
        query = self.db.query(AgentPlan).filter(AgentPlan.user_id == user_id)

        if status:
            query = query.filter(AgentPlan.status == status)

        if plan_type:
            query = query.filter(AgentPlan.plan_type == plan_type)

        if not include_simulations:
            query = query.filter(AgentPlan.is_simulation == False)

        return (
            query.order_by(AgentPlan.updated_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def get_active_plans(self, user_id: int) -> List[AgentPlan]:
        """Get active plans for a user"""
        return self.get_user_plans(user_id, status=PlanStatus.ACTIVE)

    def add_step(
        self,
        plan_id: int,
        title: str,
        description: str = None,
        action_type: str = None,
        action_payload: Dict = None,
    ) -> Optional[AgentPlan]:
        """Add a step to a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        plan.add_step(title, description, action_type, action_payload)
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def add_steps(
        self,
        plan_id: int,
        steps: List[Dict],
    ) -> Optional[AgentPlan]:
        """Add multiple steps to a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        for step in steps:
            plan.add_step(
                title=step.get("title"),
                description=step.get("description"),
                action_type=step.get("action_type"),
                action_payload=step.get("action_payload"),
            )

        self.db.commit()
        self.db.refresh(plan)
        return plan

    def update_step_status(
        self,
        plan_id: int,
        step_index: int,
        status: StepStatus,
        reason: str = None,
    ) -> Optional[AgentPlan]:
        """Update a step's status"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        plan.update_step_status(step_index, status, reason)

        # Check if all steps are done
        all_done = all(
            s["status"] in [StepStatus.DONE.value, StepStatus.SKIPPED.value]
            for s in plan.steps
        )
        if all_done and plan.status == PlanStatus.ACTIVE:
            plan.complete()

        self.db.commit()
        self.db.refresh(plan)
        return plan

    def start_next_step(self, plan_id: int) -> Optional[AgentPlan]:
        """Start the next pending step"""
        plan = self.get_plan(plan_id)
        if not plan or plan.status != PlanStatus.ACTIVE:
            return None

        for i, step in enumerate(plan.steps):
            if step["status"] == StepStatus.PENDING.value:
                plan.update_step_status(i, StepStatus.RUNNING)
                break

        self.db.commit()
        self.db.refresh(plan)
        return plan

    def complete_current_step(
        self,
        plan_id: int,
        success: bool = True,
        reason: str = None,
    ) -> Optional[AgentPlan]:
        """Complete the current running step"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        for i, step in enumerate(plan.steps):
            if step["status"] == StepStatus.RUNNING.value:
                new_status = StepStatus.DONE if success else StepStatus.FAILED
                plan.update_step_status(i, new_status, reason)
                break

        self.db.commit()
        self.db.refresh(plan)
        return plan

    def start_plan(self, plan_id: int) -> Optional[AgentPlan]:
        """Start executing a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        plan.start()
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def pause_plan(self, plan_id: int) -> Optional[AgentPlan]:
        """Pause a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        plan.status = PlanStatus.PAUSED
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def resume_plan(self, plan_id: int) -> Optional[AgentPlan]:
        """Resume a paused plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        plan.status = PlanStatus.ACTIVE
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def complete_plan(self, plan_id: int, success: bool = True) -> Optional[AgentPlan]:
        """Complete a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        plan.complete(success)
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def cancel_plan(self, plan_id: int) -> Optional[AgentPlan]:
        """Cancel a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        plan.cancel()
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def create_simulation(
        self,
        plan_id: int,
        what_if_params: Dict,
    ) -> Optional[AgentPlan]:
        """Create a what-if simulation from an existing plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return None

        simulation = plan.create_simulation(what_if_params)
        self.db.add(simulation)
        self.db.commit()
        self.db.refresh(simulation)
        return simulation

    def get_plan_simulations(self, plan_id: int) -> List[AgentPlan]:
        """Get all simulations for a plan"""
        return (
            self.db.query(AgentPlan)
            .filter(
                AgentPlan.parent_plan_id == plan_id,
                AgentPlan.is_simulation == True,
            )
            .all()
        )

    def delete_plan(self, plan_id: int) -> bool:
        """Delete a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return False

        self.db.delete(plan)
        self.db.commit()
        return True

    def get_plan_progress_summary(self, plan_id: int) -> Dict[str, Any]:
        """Get a detailed progress summary for a plan"""
        plan = self.get_plan(plan_id)
        if not plan:
            return {}

        step_statuses = {}
        for status in StepStatus:
            step_statuses[status.value] = sum(
                1 for s in plan.steps if s["status"] == status.value
            )

        return {
            "plan_id": plan.id,
            "title": plan.title,
            "status": plan.status.value,
            "progress": plan.progress,
            "current_step": plan.current_step,
            "total_steps": plan.total_steps,
            "step_statuses": step_statuses,
            "started_at": plan.started_at.isoformat() if plan.started_at else None,
            "completed_at": plan.completed_at.isoformat() if plan.completed_at else None,
            "estimated_duration": plan.estimated_duration,
        }
