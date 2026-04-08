"""
Audit API Router
Endpoints for viewing and managing audit logs
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.audit_log import AuditLog, AuditActionType
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["Audit"])


# ============ Pydantic Schemas ============

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int]
    agent_type: Optional[str]
    actor_type: str
    action_type: str
    action_description: Optional[str]
    entity_type: str
    entity_id: int
    entity_name: Optional[str]
    diff: Optional[dict]
    can_undo: bool
    undone_at: Optional[datetime]
    reason: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogDetailResponse(AuditLogResponse):
    before_state: Optional[dict]
    after_state: Optional[dict]
    related_action_id: Optional[int]
    related_plan_id: Optional[int]
    notes: Optional[str]


class UndoRequest(BaseModel):
    reason: Optional[str] = None


class AuditStatisticsResponse(BaseModel):
    total: int
    by_action_type: dict
    by_actor_type: dict
    by_entity_type: dict
    undone_count: int
    agent_actions: int
    daily_counts: dict


# ============ API Endpoints ============

@router.get("/", response_model=List[AuditLogResponse])
async def get_audit_logs(
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    entity_id: Optional[int] = Query(None, description="Filter by entity ID"),
    action_type: Optional[str] = Query(None, description="Filter by action type"),
    actor_type: Optional[str] = Query(None, enum=["user", "agent", "system"]),
    days: int = Query(30, ge=1, le=365, description="Number of days to look back"),
    include_undone: bool = Query(True),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit logs for current user"""
    service = AuditService(db)
    
    action_type_enum = None
    if action_type:
        try:
            action_type_enum = AuditActionType(action_type)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid action type")
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    return service.get_logs(
        user_id=current_user.id,
        entity_type=entity_type,
        entity_id=entity_id,
        action_type=action_type_enum,
        actor_type=actor_type,
        start_date=start_date,
        include_undone=include_undone,
        limit=limit,
        offset=offset,
    )


@router.get("/me", response_model=List[AuditLogResponse])
async def get_my_audit_trail(
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit trail for current user"""
    service = AuditService(db)
    return service.get_user_audit_trail(current_user.id, days, limit)


@router.get("/agent", response_model=List[AuditLogResponse])
async def get_agent_audit_trail(
    agent_type: Optional[str] = Query(None, description="Filter by agent type"),
    days: int = Query(7, ge=1, le=30),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit trail for agent actions"""
    service = AuditService(db)
    logs = service.get_agent_audit_trail(agent_type, days, limit)
    # Filter to only show logs relevant to current user
    return [l for l in logs if l.user_id == current_user.id]


@router.get("/entity/{entity_type}/{entity_id}", response_model=List[AuditLogDetailResponse])
async def get_entity_history(
    entity_type: str,
    entity_id: int,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get change history for a specific entity"""
    service = AuditService(db)
    logs = service.get_entity_history(entity_type, entity_id, limit)
    
    # Filter to only show logs relevant to current user (or admin can see all)
    # For now, just check user_id
    return [l for l in logs if l.user_id == current_user.id or not l.user_id]


@router.get("/undoable", response_model=List[AuditLogResponse])
async def get_undoable_actions(
    entity_type: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get actions that can be undone"""
    service = AuditService(db)
    return service.get_undoable_actions(current_user.id, entity_type, limit)


@router.get("/statistics", response_model=AuditStatisticsResponse)
async def get_audit_statistics(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit statistics for current user"""
    service = AuditService(db)
    return service.get_statistics(current_user.id, days)


@router.get("/search", response_model=List[AuditLogResponse])
async def search_audit_logs(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Search audit logs"""
    service = AuditService(db)
    logs = service.search_logs(q, limit)
    # Filter to only show logs relevant to current user
    return [l for l in logs if l.user_id == current_user.id]


@router.get("/{log_id}", response_model=AuditLogDetailResponse)
async def get_audit_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific audit log with full details"""
    service = AuditService(db)
    log = service.get_log(log_id)
    
    if not log:
        raise HTTPException(status_code=404, detail="Audit log not found")
    
    if log.user_id and log.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return log


@router.post("/{log_id}/undo", response_model=AuditLogResponse)
async def undo_logged_action(
    log_id: int,
    undo_request: UndoRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Undo an action based on its audit log"""
    service = AuditService(db)
    log = service.get_log(log_id)
    
    if not log:
        raise HTTPException(status_code=404, detail="Audit log not found")
    
    if log.user_id and log.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if not log.can_undo:
        raise HTTPException(status_code=400, detail="This action cannot be undone")
    
    if log.undone_at:
        raise HTTPException(status_code=400, detail="This action has already been undone")
    
    undone_log = service.undo_action(log_id, current_user.id, undo_request.reason)
    
    if not undone_log:
        raise HTTPException(status_code=500, detail="Failed to undo action")
    
    return undone_log
