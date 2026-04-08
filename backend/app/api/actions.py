"""
Actions API Router
Endpoints for managing agent actions with approval and execution
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.agent_action import AgentAction, ActionType, ActionStatus, RiskLevel
from app.services.action_service import ActionService

router = APIRouter(prefix="/actions", tags=["Actions"])


# ============ Pydantic Schemas ============

class ActionCreate(BaseModel):
    action_type: ActionType
    title: str = Field(..., min_length=1, max_length=255)
    payload: dict
    description: Optional[str] = None
    plan_id: Optional[int] = None
    target_entity_type: Optional[str] = None
    target_entity_id: Optional[int] = None
    target_user_ids: Optional[List[int]] = None
    preview_data: Optional[dict] = None
    impact_summary: Optional[str] = None
    risks: Optional[List[str]] = None
    alternatives: Optional[List[dict]] = None
    requires_approval: Optional[bool] = None
    can_undo: bool = False
    undo_payload: Optional[dict] = None
    tags: Optional[List[str]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "action_type": "register_course",
                "title": "Đăng ký môn Trí tuệ nhân tạo",
                "payload": {"course_id": 123, "section_id": 456},
                "description": "Đăng ký lớp AI-01 học kỳ 2",
                "target_entity_type": "enrollment",
                "impact_summary": "Đăng ký 3 tín chỉ",
                "risks": ["Lịch học có thể xung đột"],
            }
        }


class ActionApprove(BaseModel):
    execute_now: bool = False


class ActionReject(BaseModel):
    reason: Optional[str] = None


class ActionSchedule(BaseModel):
    scheduled_for: datetime


class ActionResponse(BaseModel):
    id: int
    plan_id: Optional[int]
    user_id: int
    created_by_agent: Optional[str]
    action_type: str
    title: str
    description: Optional[str]
    target_entity_type: Optional[str]
    target_entity_id: Optional[int]
    impact_summary: Optional[str]
    affected_count: int
    risk_level: str
    risks: Optional[List[str]]
    alternatives: Optional[List[dict]]
    status: str
    requires_approval: bool
    approval_id: Optional[int]
    can_undo: bool
    scheduled_for: Optional[datetime]
    executed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ActionWithPreviewResponse(ActionResponse):
    payload: dict
    preview_data: Optional[dict]


class ActionStatisticsResponse(BaseModel):
    total: int
    by_status: dict
    by_risk: dict
    by_type: dict
    pending_count: int
    executed_count: int
    undone_count: int


# ============ API Endpoints ============

@router.post("/", response_model=ActionResponse, status_code=201)
async def create_action(
    action_data: ActionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new action"""
    service = ActionService(db)
    
    action = service.create_action(
        user_id=current_user.id,
        action_type=action_data.action_type,
        title=action_data.title,
        payload=action_data.payload,
        description=action_data.description,
        plan_id=action_data.plan_id,
        target_entity_type=action_data.target_entity_type,
        target_entity_id=action_data.target_entity_id,
        target_user_ids=action_data.target_user_ids,
        preview_data=action_data.preview_data,
        impact_summary=action_data.impact_summary,
        affected_count=len(action_data.target_user_ids) if action_data.target_user_ids else 1,
        risks=action_data.risks,
        alternatives=action_data.alternatives,
        requires_approval=action_data.requires_approval,
        can_undo=action_data.can_undo,
        undo_payload=action_data.undo_payload,
        tags=action_data.tags,
    )
    return action


@router.get("/", response_model=List[ActionResponse])
async def get_actions(
    status: Optional[str] = Query(None, description="Filter by status"),
    action_type: Optional[str] = Query(None, description="Filter by type"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user's actions"""
    service = ActionService(db)
    
    action_status = ActionStatus(status) if status else None
    action_type_enum = ActionType(action_type) if action_type else None
    
    return service.get_user_actions(
        user_id=current_user.id,
        status=action_status,
        action_type=action_type_enum,
        limit=limit,
        offset=offset,
    )


@router.get("/pending", response_model=List[ActionResponse])
async def get_pending_actions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get pending actions awaiting approval"""
    service = ActionService(db)
    return service.get_pending_actions(current_user.id)


@router.get("/statistics", response_model=ActionStatisticsResponse)
async def get_action_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get action statistics for current user"""
    service = ActionService(db)
    return service.get_action_statistics(current_user.id)


@router.get("/{action_id}", response_model=ActionWithPreviewResponse)
async def get_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific action with preview data"""
    service = ActionService(db)
    action = service.get_action(action_id)
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    if action.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return action


@router.post("/{action_id}/approve", response_model=ActionResponse)
async def approve_action(
    action_id: int,
    approve_data: ActionApprove,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve an action"""
    service = ActionService(db)
    action = service.get_action(action_id)
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    if action.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if action.status != ActionStatus.PENDING:
        raise HTTPException(status_code=400, detail="Action is not pending approval")
    
    return service.approve_action(
        action_id=action_id,
        approver_id=current_user.id,
        execute_now=approve_data.execute_now,
    )


@router.post("/{action_id}/reject", response_model=ActionResponse)
async def reject_action(
    action_id: int,
    reject_data: ActionReject,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reject an action"""
    service = ActionService(db)
    action = service.get_action(action_id)
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    if action.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if action.status != ActionStatus.PENDING:
        raise HTTPException(status_code=400, detail="Action is not pending approval")
    
    return service.reject_action(action_id, reject_data.reason)


@router.post("/{action_id}/execute", response_model=ActionResponse)
async def execute_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Execute an approved action"""
    service = ActionService(db)
    action = service.get_action(action_id)
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    if action.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if action.status not in [ActionStatus.APPROVED, ActionStatus.SCHEDULED]:
        raise HTTPException(status_code=400, detail="Action is not ready for execution")
    
    return service.execute_action(action_id)


@router.post("/{action_id}/schedule", response_model=ActionResponse)
async def schedule_action(
    action_id: int,
    schedule_data: ActionSchedule,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Schedule an action for later execution"""
    service = ActionService(db)
    action = service.get_action(action_id)
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    if action.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.schedule_action(action_id, schedule_data.scheduled_for)


@router.post("/{action_id}/undo", response_model=ActionResponse)
async def undo_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Undo an executed action"""
    service = ActionService(db)
    action = service.get_action(action_id)
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    if action.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if not action.can_undo:
        raise HTTPException(status_code=400, detail="This action cannot be undone")
    
    if action.status != ActionStatus.EXECUTED:
        raise HTTPException(status_code=400, detail="Only executed actions can be undone")
    
    return service.undo_action(action_id)


@router.post("/{action_id}/cancel", response_model=ActionResponse)
async def cancel_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cancel a pending action"""
    service = ActionService(db)
    action = service.get_action(action_id)
    
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    if action.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if action.status in [ActionStatus.EXECUTED, ActionStatus.UNDONE]:
        raise HTTPException(status_code=400, detail="Cannot cancel this action")
    
    return service.cancel_action(action_id)


@router.get("/plan/{plan_id}", response_model=List[ActionResponse])
async def get_plan_actions(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all actions for a plan"""
    service = ActionService(db)
    return service.get_plan_actions(plan_id)


@router.get("/risk/{risk_level}", response_model=List[ActionResponse])
async def get_actions_by_risk(
    risk_level: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get actions by risk level"""
    try:
        risk = RiskLevel(risk_level)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid risk level")
    
    service = ActionService(db)
    return service.get_actions_by_risk_level(current_user.id, risk)
