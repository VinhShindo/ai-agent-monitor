"""
Task Orchestrator Service
Manages task lifecycle and state transitions for AI Agent system
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.models.task import Task, TaskType, TaskStatus, TaskPriority
from app.models.user import User
from app.models.student import Student


class TaskOrchestrator:
    """
    Orchestrates task lifecycle management
    Implements state machine for task transitions
    """

    def __init__(self, db: Session):
        self.db = db

    def create_task(
        self,
        task_type: TaskType,
        title: str,
        owner_id: int,
        description: str = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        student_id: int = None,
        cohort_id: int = None,
        course_id: int = None,
        deadline: datetime = None,
        extra_data: Dict[str, Any] = None,
        **kwargs
    ) -> Task:
        """Create a new task"""
        task = Task(
            task_type=task_type,
            title=title,
            description=description,
            owner_id=owner_id,
            priority=priority,
            status=TaskStatus.OPEN,
            student_id=student_id,
            cohort_id=cohort_id,
            course_id=course_id,
            deadline=deadline,
            extra_data=extra_data or {},
            created_at=datetime.utcnow(),
            **kwargs
        )
        
        # Add creation action to history
        task.add_action("task_created", {
            "task_type": task_type.value,
            "priority": priority.value
        })
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def get_task(self, task_id: int) -> Optional[Task]:
        """Get task by ID"""
        return self.db.query(Task).filter(Task.id == task_id).first()

    def list_tasks(
        self,
        owner_id: int = None,
        assignee_id: int = None,
        status: TaskStatus = None,
        task_type: TaskType = None,
        student_id: int = None,
        priority: TaskPriority = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Task]:
        """List tasks with filters"""
        query = self.db.query(Task)
        
        if owner_id:
            query = query.filter(Task.owner_id == owner_id)
        if assignee_id:
            query = query.filter(Task.assignee_id == assignee_id)
        if status:
            query = query.filter(Task.status == status)
        if task_type:
            query = query.filter(Task.task_type == task_type)
        if student_id:
            query = query.filter(Task.student_id == student_id)
        if priority:
            query = query.filter(Task.priority == priority)
        
        query = query.order_by(Task.created_at.desc())
        query = query.limit(limit).offset(offset)
        
        return query.all()

    def transition_task(
        self,
        task_id: int,
        new_status: TaskStatus,
        notes: str = None,
        result: str = None
    ) -> Task:
        """
        Transition task to new status
        Validates state machine rules
        """
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        # Validate transition
        if not task.can_transition_to(new_status):
            raise ValueError(
                f"Invalid transition from {task.status.value} to {new_status.value}"
            )
        
        old_status = task.status
        task.status = new_status
        task.updated_at = datetime.utcnow()
        
        # Update timestamps based on status
        if new_status == TaskStatus.COLLECTING_CONTEXT and not task.started_at:
            task.started_at = datetime.utcnow()
        elif new_status in [TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            task.completed_at = datetime.utcnow()
        
        # Add to action history
        task.add_action("status_transition", {
            "from": old_status.value,
            "to": new_status.value,
            "notes": notes
        })
        
        if notes:
            task.agent_notes = notes
        if result:
            task.result = result
        
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def update_context(self, task_id: int, context_data: Dict[str, Any]) -> Task:
        """Update task context package"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        task.context_package = context_data
        task.add_action("context_updated", {
            "keys": list(context_data.keys())
        })
        
        # Auto-transition to PLANNING if in COLLECTING_CONTEXT
        if task.status == TaskStatus.COLLECTING_CONTEXT:
            task.status = TaskStatus.PLANNING
            task.add_action("auto_transition", {
                "from": TaskStatus.COLLECTING_CONTEXT.value,
                "to": TaskStatus.PLANNING.value,
                "reason": "context_collected"
            })
        
        task.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def update_plan(self, task_id: int, plan_data: Dict[str, Any]) -> Task:
        """Update task plan"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        task.plan_data = plan_data
        task.add_action("plan_updated", {
            "steps_count": len(plan_data.get("steps", []))
        })
        
        # Auto-transition to ACTING if in PLANNING
        if task.status == TaskStatus.PLANNING:
            task.status = TaskStatus.ACTING
            task.add_action("auto_transition", {
                "from": TaskStatus.PLANNING.value,
                "to": TaskStatus.ACTING.value,
                "reason": "plan_ready"
            })
        
        task.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def record_tool_usage(
        self,
        task_id: int,
        tool_name: str,
        tool_result: Dict[str, Any] = None
    ) -> Task:
        """Record tool usage in task"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        task.add_tool_usage(tool_name, tool_result)
        task.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def complete_task(
        self,
        task_id: int,
        success: bool,
        result: str,
        follow_up_needed: bool = False,
        follow_up_date: datetime = None
    ) -> Task:
        """Complete a task"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        if follow_up_needed:
            task.status = TaskStatus.FOLLOW_UP
            task.follow_up_date = follow_up_date or (datetime.utcnow() + timedelta(days=7))
        else:
            task.status = TaskStatus.DONE
            task.completed_at = datetime.utcnow()
        
        task.success = success
        task.result = result
        task.updated_at = datetime.utcnow()
        
        task.add_action("task_completed", {
            "success": success,
            "follow_up_needed": follow_up_needed
        })
        
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def fail_task(self, task_id: int, reason: str) -> Task:
        """Mark task as failed"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        task.status = TaskStatus.FAILED
        task.success = False
        task.failure_reason = reason
        task.completed_at = datetime.utcnow()
        task.updated_at = datetime.utcnow()
        
        task.add_action("task_failed", {"reason": reason})
        
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def assign_task(self, task_id: int, assignee_id: int) -> Task:
        """Assign task to user/agent"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        task.assignee_id = assignee_id
        task.updated_at = datetime.utcnow()
        
        task.add_action("task_assigned", {"assignee_id": assignee_id})
        
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def get_pending_tasks(self, limit: int = 50) -> List[Task]:
        """Get tasks that need attention"""
        return self.db.query(Task).filter(
            Task.status.in_([
                TaskStatus.OPEN,
                TaskStatus.COLLECTING_CONTEXT,
                TaskStatus.PLANNING,
                TaskStatus.ACTING,
                TaskStatus.WAITING_APPROVAL
            ])
        ).order_by(
            Task.priority.desc(),
            Task.created_at.asc()
        ).limit(limit).all()

    def get_overdue_tasks(self) -> List[Task]:
        """Get tasks past deadline"""
        return self.db.query(Task).filter(
            Task.deadline < datetime.utcnow(),
            Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED, TaskStatus.FAILED])
        ).all()

    def get_follow_up_tasks(self) -> List[Task]:
        """Get tasks needing follow-up"""
        return self.db.query(Task).filter(
            Task.status == TaskStatus.FOLLOW_UP,
            Task.follow_up_date <= datetime.utcnow(),
            Task.follow_up_completed == False
        ).all()

    def get_task_stats(self, owner_id: int = None) -> Dict[str, Any]:
        """Get task statistics"""
        query = self.db.query(Task)
        if owner_id:
            query = query.filter(Task.owner_id == owner_id)
        
        total = query.count()
        
        stats = {
            "total": total,
            "by_status": {},
            "by_type": {},
            "by_priority": {},
            "success_rate": 0.0
        }
        
        # Count by status
        for status in TaskStatus:
            count = query.filter(Task.status == status).count()
            stats["by_status"][status.value] = count
        
        # Count by type
        for task_type in TaskType:
            count = query.filter(Task.task_type == task_type).count()
            stats["by_type"][task_type.value] = count
        
        # Count by priority
        for priority in TaskPriority:
            count = query.filter(Task.priority == priority).count()
            stats["by_priority"][priority.value] = count
        
        # Success rate
        completed = query.filter(Task.status == TaskStatus.DONE).count()
        successful = query.filter(Task.success == True).count()
        if completed > 0:
            stats["success_rate"] = (successful / completed) * 100
        
        return stats

    def retry_failed_task(self, task_id: int) -> Task:
        """Retry a failed task"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        if task.status != TaskStatus.FAILED:
            raise ValueError(f"Task is not in FAILED state")
        
        task.status = TaskStatus.OPEN
        task.success = None
        task.failure_reason = None
        task.updated_at = datetime.utcnow()
        
        task.add_action("task_retried", {})
        
        self.db.commit()
        self.db.refresh(task)
        
        return task

    def cancel_task(self, task_id: int, reason: str = None) -> Task:
        """Cancel a task"""
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        if task.status in [TaskStatus.DONE, TaskStatus.CANCELLED]:
            raise ValueError(f"Cannot cancel task in {task.status.value} state")
        
        task.status = TaskStatus.CANCELLED
        task.completed_at = datetime.utcnow()
        task.updated_at = datetime.utcnow()
        
        task.add_action("task_cancelled", {"reason": reason})
        
        self.db.commit()
        self.db.refresh(task)
        
        return task
