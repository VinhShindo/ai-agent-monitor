"""
Plans API Router
Endpoints for managing agent plans
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.agent_plan import AgentPlan, PlanType, PlanStatus, StepStatus
from app.services.plan_service import PlanService

router = APIRouter(prefix="/plans", tags=["Plans"])


# ============ Pydantic Schemas ============

class StepCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    action_type: Optional[str] = None
    action_payload: Optional[dict] = None


class PlanCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    plan_type: PlanType = PlanType.CUSTOM
    steps: Optional[List[StepCreate]] = None
    goal_id: Optional[int] = None
    context_data: Optional[dict] = None
    estimated_duration: Optional[int] = None
    tags: Optional[List[str]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Đăng ký môn học kỳ 2",
                "description": "Kế hoạch đăng ký các môn học mới",
                "plan_type": "registration",
                "steps": [
                    {"title": "Kiểm tra điều kiện tiên quyết", "description": "Xác nhận đã hoàn thành các môn yêu cầu"},
                    {"title": "Chọn lớp học phần", "description": "Chọn các lớp phù hợp với lịch"},
                    {"title": "Đăng ký lớp học", "action_type": "register_course"},
                ],
            }
        }


class StepStatusUpdate(BaseModel):
    status: str
    reason: Optional[str] = None


class WhatIfParams(BaseModel):
    params: dict = Field(..., description="Parameters for what-if simulation")


class PlanResponse(BaseModel):
    id: int
    user_id: int
    task_id: Optional[int]
    conversation_id: Optional[int]
    plan_type: str
    title: str
    description: Optional[str]
    steps: List[dict]
    current_step: int
    total_steps: int
    status: str
    progress: int
    is_simulation: bool
    parent_plan_id: Optional[int]
    goal_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class PlanProgressResponse(BaseModel):
    plan_id: int
    title: str
    status: str
    progress: int
    current_step: int
    total_steps: int
    step_statuses: dict
    started_at: Optional[str]
    completed_at: Optional[str]
    estimated_duration: Optional[int]


# ============ API Endpoints ============

@router.post("/", response_model=PlanResponse, status_code=201)
async def create_plan(
    plan_data: PlanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new plan"""
    service = PlanService(db)
    
    plan = service.create_plan(
        user_id=current_user.id,
        title=plan_data.title,
        description=plan_data.description,
        plan_type=plan_data.plan_type,
        goal_id=plan_data.goal_id,
        context_data=plan_data.context_data,
        estimated_duration=plan_data.estimated_duration,
        tags=plan_data.tags,
    )
    
    # Add steps if provided
    if plan_data.steps:
        service.add_steps(plan.id, [s.model_dump() for s in plan_data.steps])
    
    return service.get_plan(plan.id)


@router.get("/", response_model=List[PlanResponse])
async def get_plans(
    status: Optional[str] = Query(None, description="Filter by status"),
    plan_type: Optional[str] = Query(None, description="Filter by type"),
    include_simulations: bool = Query(False),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user's plans"""
    service = PlanService(db)
    
    plan_status = PlanStatus(status) if status else None
    plan_type_enum = PlanType(plan_type) if plan_type else None
    
    return service.get_user_plans(
        user_id=current_user.id,
        status=plan_status,
        plan_type=plan_type_enum,
        include_simulations=include_simulations,
        limit=limit,
        offset=offset,
    )


@router.get("/active", response_model=List[PlanResponse])
async def get_active_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user's active plans"""
    service = PlanService(db)
    return service.get_active_plans(current_user.id)


@router.get("/{plan_id}", response_model=PlanResponse)
async def get_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return plan


@router.get("/{plan_id}/progress", response_model=PlanProgressResponse)
async def get_plan_progress(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get detailed progress for a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.get_plan_progress_summary(plan_id)


@router.post("/{plan_id}/steps", response_model=PlanResponse)
async def add_step(
    plan_id: int,
    step_data: StepCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a step to a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.add_step(
        plan_id=plan_id,
        title=step_data.title,
        description=step_data.description,
        action_type=step_data.action_type,
        action_payload=step_data.action_payload,
    )


@router.patch("/{plan_id}/steps/{step_index}/status", response_model=PlanResponse)
async def update_step_status(
    plan_id: int,
    step_index: int,
    status_update: StepStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a step's status"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    try:
        status = StepStatus(status_update.status)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    return service.update_step_status(
        plan_id=plan_id,
        step_index=step_index,
        status=status,
        reason=status_update.reason,
    )


@router.post("/{plan_id}/start", response_model=PlanResponse)
async def start_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Start executing a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.start_plan(plan_id)


@router.post("/{plan_id}/pause", response_model=PlanResponse)
async def pause_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Pause a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.pause_plan(plan_id)


@router.post("/{plan_id}/resume", response_model=PlanResponse)
async def resume_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Resume a paused plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.resume_plan(plan_id)


@router.post("/{plan_id}/cancel", response_model=PlanResponse)
async def cancel_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cancel a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.cancel_plan(plan_id)


@router.post("/{plan_id}/simulate", response_model=PlanResponse)
async def create_simulation(
    plan_id: int,
    what_if: WhatIfParams,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a what-if simulation from a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.create_simulation(plan_id, what_if.params)


@router.get("/{plan_id}/simulations", response_model=List[PlanResponse])
async def get_simulations(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all simulations for a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.get_plan_simulations(plan_id)


@router.delete("/{plan_id}", status_code=204)
async def delete_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a plan"""
    service = PlanService(db)
    plan = service.get_plan(plan_id)
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    if plan.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    service.delete_plan(plan_id)
    return None
