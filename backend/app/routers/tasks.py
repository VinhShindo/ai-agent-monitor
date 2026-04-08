"""
Task Management API Router
Provides endpoints for task CRUD and lifecycle management
"""
import asyncio
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.database import get_db
from app.models.user import User
from app.models.task import Task, TaskType, TaskStatus, TaskPriority
from app.services.task_orchestrator import TaskOrchestrator
from app.routers.auth import get_current_user


router = APIRouter(prefix="/api/tasks", tags=["tasks"])


# Pydantic schemas
class TaskCreate(BaseModel):
    task_type: TaskType
    title: str
    description: Optional[str] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    student_id: Optional[int] = None
    cohort_id: Optional[int] = None
    course_id: Optional[int] = None
    deadline: Optional[datetime] = None
    extra_data: Optional[dict] = None
    target_user_id: Optional[int] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    deadline: Optional[datetime] = None
    agent_notes: Optional[str] = None
    extra_data: Optional[dict] = None

class TaskTransition(BaseModel):
    new_status: TaskStatus
    notes: Optional[str] = None
    result: Optional[str] = None

class TaskComplete(BaseModel):
    success: bool
    result: str
    follow_up_needed: bool = False
    follow_up_date: Optional[datetime] = None

class TaskAssign(BaseModel):
    assignee_id: int

class ContextUpdate(BaseModel):
    context_data: dict

class PlanUpdate(BaseModel):
    plan_data: dict

class TaskResponse(BaseModel):
    id: int
    task_type: str
    title: str
    description: Optional[str]
    status: str
    priority: str
    owner_id: int
    assignee_id: Optional[int]
    student_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    deadline: Optional[datetime]

    class Config:
        from_attributes = True


# ──────────────────────────────────────────────────────
#  IMPORTANT: Specific path routes MUST come BEFORE
#  parameterized /{task_id} routes, otherwise FastAPI
#  will try to parse "queue", "stats", etc. as task IDs.
# ──────────────────────────────────────────────────────


# ── Queue / Stats / My-Tasks routes (NO path params) ──

@router.get("/queue/pending", response_model=List[dict])
async def get_pending_tasks(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get pending tasks that need attention"""
    orchestrator = TaskOrchestrator(db)
    tasks = orchestrator.get_pending_tasks(limit)
    return [task.to_dict() for task in tasks]


@router.get("/queue/overdue", response_model=List[dict])
async def get_overdue_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get overdue tasks"""
    orchestrator = TaskOrchestrator(db)
    tasks = orchestrator.get_overdue_tasks()
    return [task.to_dict() for task in tasks]


@router.get("/queue/follow-up", response_model=List[dict])
async def get_follow_up_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get tasks needing follow-up"""
    orchestrator = TaskOrchestrator(db)
    tasks = orchestrator.get_follow_up_tasks()
    return [task.to_dict() for task in tasks]


@router.get("/stats/overview", response_model=dict)
async def get_task_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get task statistics"""
    orchestrator = TaskOrchestrator(db)
    
    # Users see their own stats, admin sees all
    if current_user.role and current_user.role.name in ["admin", "staff"]:
        owner_id = None
    else:
        owner_id = current_user.id
    
    stats = orchestrator.get_task_stats(owner_id)
    return stats


@router.get("/my-tasks", response_model=List[dict])
async def get_my_tasks(
    status_filter: Optional[TaskStatus] = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get tasks owned by, assigned to, or associated with the current user"""
    from sqlalchemy import or_
    from app.models.student import Student
    
    query = db.query(Task)
    
    # Build OR condition: owner_id matches OR student's user_id matches
    conditions = [Task.owner_id == current_user.id]
    
    # Also include tasks where student_id matches this user's student record
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if student:
        conditions.append(Task.student_id == student.id)
    
    # Also include tasks assigned to this user
    conditions.append(Task.assignee_id == current_user.id)
    
    query = query.filter(or_(*conditions))
    
    if status_filter:
        query = query.filter(Task.status == status_filter)
    
    query = query.order_by(Task.created_at.desc()).limit(limit)
    tasks = query.all()
    
    return [task.to_dict() for task in tasks]


# ── List / Create (root path) ──

@router.get("/", response_model=List[dict])
async def list_tasks(
    status: Optional[TaskStatus] = None,
    task_type: Optional[TaskType] = None,
    priority: Optional[TaskPriority] = None,
    student_id: Optional[int] = None,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List tasks with filters"""
    orchestrator = TaskOrchestrator(db)
    
    # Users can see their own tasks or tasks assigned to them
    # Admin/staff can see all tasks
    if current_user.role and current_user.role.name in ["admin", "staff"]:
        owner_id = None  # See all
    else:
        owner_id = current_user.id
    
    tasks = orchestrator.list_tasks(
        owner_id=owner_id,
        status=status,
        task_type=task_type,
        student_id=student_id,
        priority=priority,
        limit=limit,
        offset=offset
    )
    
    return [task.to_dict() for task in tasks]


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new task"""
    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.create_task(
            task_type=task_data.task_type,
            title=task_data.title,
            description=task_data.description,
            owner_id=current_user.id,
            priority=task_data.priority,
            student_id=task_data.student_id,
            cohort_id=task_data.cohort_id,
            course_id=task_data.course_id,
            deadline=task_data.deadline,
            extra_data=task_data.extra_data,
            target_user_id=task_data.target_user_id
        )
        return task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ── Individual task routes (with {task_id} param) ──

@router.get("/{task_id}", response_model=dict)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get task by ID"""
    orchestrator = TaskOrchestrator(db)
    task = orchestrator.get_task(task_id)
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )
    
    # Check permissions
    if task.owner_id != current_user.id and task.assignee_id != current_user.id:
        if not current_user.role or current_user.role.name not in ["admin", "staff"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this task"
            )
    
    return task.to_dict()


@router.put("/{task_id}", response_model=dict)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update task details"""
    orchestrator = TaskOrchestrator(db)
    task = orchestrator.get_task(task_id)
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )
    
    # Check permissions
    if task.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task"
        )
    
    # Update fields
    if task_data.title:
        task.title = task_data.title
    if task_data.description:
        task.description = task_data.description
    if task_data.priority:
        task.priority = task_data.priority
    if task_data.deadline:
        task.deadline = task_data.deadline
    if task_data.agent_notes:
        task.agent_notes = task_data.agent_notes
    if task_data.extra_data:
        task.extra_data = task_data.extra_data
    
    task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    
    return task.to_dict()


@router.post("/{task_id}/transition", response_model=dict)
async def transition_task(
    task_id: int,
    transition_data: TaskTransition,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Transition task to new status"""
    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.transition_task(
            task_id=task_id,
            new_status=transition_data.new_status,
            notes=transition_data.notes,
            result=transition_data.result
        )
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.patch("/{task_id}/context", response_model=dict)
@router.post("/{task_id}/context", response_model=dict)
async def update_task_context(
    task_id: int,
    context_data: ContextUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update task context package"""
    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.update_context(task_id, context_data.context_data)
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.patch("/{task_id}/plan", response_model=dict)
@router.post("/{task_id}/plan", response_model=dict)
async def update_task_plan(
    task_id: int,
    plan_data: PlanUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update task plan"""
    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.update_plan(task_id, plan_data.plan_data)
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{task_id}/complete", response_model=dict)
async def complete_task(
    task_id: int,
    complete_data: TaskComplete,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Complete a task"""
    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.complete_task(
            task_id=task_id,
            success=complete_data.success,
            result=complete_data.result,
            follow_up_needed=complete_data.follow_up_needed,
            follow_up_date=complete_data.follow_up_date
        )
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


class FailTaskBody(BaseModel):
    error_message: Optional[str] = None
    reason: Optional[str] = None


@router.post("/{task_id}/fail")
async def fail_task(
    task_id: int,
    body: FailTaskBody = FailTaskBody(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark task as failed"""
    orchestrator = TaskOrchestrator(db)
    reason = body.error_message or body.reason or "Task failed"
    try:
        task = orchestrator.fail_task(task_id, reason)
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{task_id}/assign", response_model=dict)
async def assign_task(
    task_id: int,
    assign_data: TaskAssign,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Assign task to user/agent"""
    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.assign_task(task_id, assign_data.assignee_id)
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{task_id}/retry", response_model=dict)
async def retry_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retry a failed task"""
    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.retry_failed_task(task_id)
        return task.to_dict()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


class CancelTaskBody(BaseModel):
    reason: Optional[str] = None


@router.post("/{task_id}/cancel", status_code=status.HTTP_200_OK)
async def cancel_task_post(
    task_id: int,
    body: CancelTaskBody = CancelTaskBody(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel a task (POST variant used by frontend)"""
    orchestrator = TaskOrchestrator(db)
    try:
        task = orchestrator.cancel_task(task_id, body.reason)
        return {"message": "Task cancelled", "task": task.to_dict()}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{task_id}/run", response_model=dict)
async def run_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Trigger AI Agent to execute a task immediately"""
    orchestrator = TaskOrchestrator(db)
    task = orchestrator.get_task(task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task {task_id} not found")
    try:
        from app.services.task_runner import task_runner
        asyncio.create_task(task_runner.run_task_now(task_id))
        return {"success": True, "task_id": task_id, "status": task.status.value, "message": "Task execution triggered"}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
async def cancel_task(
    task_id: int,
    reason: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel a task"""

    orchestrator = TaskOrchestrator(db)
    
    try:
        task = orchestrator.cancel_task(task_id, reason)
        return {"message": "Task cancelled", "task": task.to_dict()}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{task_id}/approve", response_model=dict)
async def approve_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Approve a task plan - transitions WAITING_APPROVAL → ACTING for execution"""
    orchestrator = TaskOrchestrator(db)
    task = orchestrator.get_task(task_id)
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )
    
    if task.status != TaskStatus.WAITING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task is in '{task.status.value}' status, can only approve 'waiting_approval' tasks"
        )
    
    try:
        task = orchestrator.transition_task(
            task_id=task_id,
            new_status=TaskStatus.ACTING,
            notes=f"Approved by user {current_user.full_name or current_user.username}"
        )
        
        # Trigger execution immediately (không chờ poll interval 30s)
        from app.services.task_runner import task_runner
        asyncio.create_task(task_runner.run_task_now(task_id))
        
        return {"message": "Kế hoạch đã được duyệt! AI Agent đang thực hiện...", "task": task.to_dict()}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{task_id}/reject", response_model=dict)
async def reject_task(
    task_id: int,
    reason: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Reject a task plan - cancels the task"""
    orchestrator = TaskOrchestrator(db)
    task = orchestrator.get_task(task_id)
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found"
        )
    
    if task.status != TaskStatus.WAITING_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task is in '{task.status.value}' status, can only reject 'waiting_approval' tasks"
        )
    
    try:
        task = orchestrator.cancel_task(task_id, reason or "Người dùng từ chối kế hoạch")
        return {"message": "Kế hoạch đã bị từ chối.", "task": task.to_dict()}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
