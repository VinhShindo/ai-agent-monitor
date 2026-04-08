"""
Goals API Router
Endpoints for managing user goals
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.goal import Goal, GoalType, GoalStatus
from app.services.goal_service import GoalService

router = APIRouter(prefix="/goals", tags=["Goals"])


# ============ Pydantic Schemas ============

class GoalCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    goal_type: GoalType = GoalType.CUSTOM
    target_value: Optional[dict] = None
    deadline: Optional[datetime] = None
    auto_track: bool = True
    priority: int = 0
    tags: Optional[List[str]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Đạt GPA 8.5",
                "description": "Mục tiêu cải thiện điểm học kỳ này",
                "goal_type": "gpa_target",
                "target_value": {"gpa": 8.5},
                "deadline": "2025-06-30T00:00:00",
                "priority": 1,
                "tags": ["học tập", "ưu tiên"],
            }
        }


class GoalUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    target_value: Optional[dict] = None
    deadline: Optional[datetime] = None
    priority: Optional[int] = None
    auto_track: Optional[bool] = None
    tags: Optional[List[str]] = None


class GoalProgressUpdate(BaseModel):
    progress: float = Field(..., ge=0, le=100)
    current_value: Optional[dict] = None


class MilestoneCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    target: float = Field(..., ge=0, le=100)


class GoalResponse(BaseModel):
    id: int
    user_id: int
    student_id: Optional[int]
    title: str
    description: Optional[str]
    goal_type: str
    target_value: Optional[dict]
    current_value: Optional[dict]
    progress: float
    milestones: Optional[List[dict]]
    status: str
    priority: int
    auto_track: bool
    deadline: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============ API Endpoints ============

@router.post("/", response_model=GoalResponse, status_code=201)
async def create_goal(
    goal_data: GoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new goal"""
    service = GoalService(db)
    
    # Get student_id if user is a student
    student_id = None
    if hasattr(current_user, 'student') and current_user.student:
        student_id = current_user.student.id
    
    goal = service.create_goal(
        user_id=current_user.id,
        student_id=student_id,
        title=goal_data.title,
        description=goal_data.description,
        goal_type=goal_data.goal_type,
        target_value=goal_data.target_value,
        deadline=goal_data.deadline,
        auto_track=goal_data.auto_track,
        priority=goal_data.priority,
        tags=goal_data.tags,
    )
    return goal


@router.get("/", response_model=List[GoalResponse])
async def get_goals(
    status: Optional[str] = Query(None, description="Filter by status"),
    goal_type: Optional[str] = Query(None, description="Filter by type"),
    include_completed: bool = Query(False, description="Include completed goals"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user's goals"""
    service = GoalService(db)
    
    goal_status = GoalStatus(status) if status else None
    goal_type_enum = GoalType(goal_type) if goal_type else None
    
    goals = service.get_user_goals(
        user_id=current_user.id,
        status=goal_status,
        goal_type=goal_type_enum,
        include_completed=include_completed,
        limit=limit,
        offset=offset,
    )
    return goals


@router.get("/active", response_model=List[GoalResponse])
async def get_active_goals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user's active goals (for quick access)"""
    service = GoalService(db)
    return service.get_active_goals(current_user.id)


@router.get("/approaching-deadlines", response_model=List[GoalResponse])
async def get_approaching_deadlines(
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get goals with approaching deadlines"""
    service = GoalService(db)
    goals = service.get_goals_with_approaching_deadline(days)
    # Filter by user
    return [g for g in goals if g.user_id == current_user.id]


@router.get("/{goal_id}", response_model=GoalResponse)
async def get_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific goal"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this goal")
    
    return goal


@router.patch("/{goal_id}", response_model=GoalResponse)
async def update_goal(
    goal_id: int,
    update_data: GoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a goal"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this goal")
    
    updated = service.update_goal(
        goal_id=goal_id,
        title=update_data.title,
        description=update_data.description,
        target_value=update_data.target_value,
        deadline=update_data.deadline,
        priority=update_data.priority,
        tags=update_data.tags,
        auto_track=update_data.auto_track,
    )
    return updated


@router.patch("/{goal_id}/progress", response_model=GoalResponse)
async def update_goal_progress(
    goal_id: int,
    progress_data: GoalProgressUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update goal progress"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this goal")
    
    updated = service.update_progress(
        goal_id=goal_id,
        progress=progress_data.progress,
        current_value=progress_data.current_value,
    )
    return updated


@router.post("/{goal_id}/milestones", response_model=GoalResponse)
async def add_milestone(
    goal_id: int,
    milestone: MilestoneCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a milestone to a goal"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this goal")
    
    updated = service.add_milestone(
        goal_id=goal_id,
        title=milestone.title,
        target=milestone.target,
    )
    return updated


@router.post("/{goal_id}/pause", response_model=GoalResponse)
async def pause_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Pause a goal"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.pause_goal(goal_id)


@router.post("/{goal_id}/resume", response_model=GoalResponse)
async def resume_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Resume a paused goal"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.resume_goal(goal_id)


@router.post("/{goal_id}/complete", response_model=GoalResponse)
async def complete_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mark a goal as completed"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.complete_goal(goal_id)


@router.delete("/{goal_id}", status_code=204)
async def delete_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a goal"""
    service = GoalService(db)
    goal = service.get_goal(goal_id)
    
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    
    if goal.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    service.delete_goal(goal_id)
    return None


@router.get("/summary/me")
async def get_my_goals_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get summary statistics for user's goals"""
    service = GoalService(db)
    
    # Get student_id if user is a student
    student_id = None
    if hasattr(current_user, 'student') and current_user.student:
        student_id = current_user.student.id
        return service.get_student_goals_summary(student_id)
    
    # For non-students, return basic summary
    goals = service.get_user_goals(current_user.id, include_completed=True)
    return {
        "total": len(goals),
        "active": sum(1 for g in goals if g.status == GoalStatus.ACTIVE),
        "completed": sum(1 for g in goals if g.status == GoalStatus.COMPLETED),
        "average_progress": sum(g.progress for g in goals) / len(goals) if goals else 0,
    }
