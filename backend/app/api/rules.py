"""
Rules API Router
Endpoints for managing automation rules
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.automation_rule import AutomationRule, RuleType, TriggerType, RuleMode
from app.models.agent_action import ActionType
from app.services.rule_engine import RuleEngine

router = APIRouter(prefix="/rules", tags=["Rules"])


# ============ Pydantic Schemas ============

class RuleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    rule_type: RuleType = RuleType.PERSONAL_RULE
    trigger_type: TriggerType = TriggerType.EVENT_BASED
    trigger_condition: Dict = Field(..., description="Condition to trigger the rule")
    action_type: ActionType
    action_config: Dict = Field(..., description="Configuration for the action")
    requires_approval: bool = True
    mode: RuleMode = RuleMode.ASSISTED
    is_active: bool = True
    max_runs_per_day: int = 10

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Nhắc nhở nộp bài tập",
                "trigger_type": "event_based",
                "trigger_condition": {"event": "assignment_due_soon", "hours_left": 24},
                "action_type": "send_notification",
                "action_config": {"message": "Assignment {assignment_name} is due in 24h!"},
                "mode": "autopilot",
                "is_active": True
            }
        }


class RuleUpdate(BaseModel):
    name: Optional[str] = None
    trigger_condition: Optional[Dict] = None
    action_config: Optional[Dict] = None
    requires_approval: Optional[bool] = None
    mode: Optional[RuleMode] = None
    is_active: Optional[bool] = None
    max_runs_per_day: Optional[int] = None


class RuleResponse(BaseModel):
    id: int
    owner_id: int
    name: str
    rule_type: str
    trigger_type: str
    trigger_condition: Dict
    action_type: str
    action_config: Dict
    requires_approval: bool
    mode: str
    is_active: bool
    run_count: int
    last_run_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class RuleLogResponse(BaseModel):
    id: int
    rule_id: int
    trigger_event: Optional[Dict]
    action_taken: Optional[Dict]
    result: str
    created_at: datetime

    class Config:
        from_attributes = True


# ============ API Endpoints ============

@router.post("/", response_model=RuleResponse, status_code=201)
async def create_rule(
    rule_data: RuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new automation rule"""
    service = RuleEngine(db)
    
    rule = service.create_rule(
        owner_id=current_user.id,
        name=rule_data.name,
        rule_type=rule_data.rule_type,
        trigger_type=rule_data.trigger_type,
        trigger_condition=rule_data.trigger_condition,
        action_type=rule_data.action_type,
        action_config=rule_data.action_config,
        requires_approval=rule_data.requires_approval,
        mode=rule_data.mode,
        is_active=rule_data.is_active,
        max_runs_per_day=rule_data.max_runs_per_day,
    )
    return rule


@router.get("/", response_model=List[RuleResponse])
async def get_rules(
    is_active: Optional[bool] = Query(None),
    rule_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user's automation rules"""
    service = RuleEngine(db)
    
    type_enum = RuleType(rule_type) if rule_type else None
    
    return service.get_user_rules(
        user_id=current_user.id,
        rule_type=type_enum,
        is_active=is_active,
    )


@router.get("/{rule_id}", response_model=RuleResponse)
async def get_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific rule"""
    service = RuleEngine(db)
    rule = service.get_rule(rule_id)
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
        
    if rule.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
        
    return rule


@router.patch("/{rule_id}", response_model=RuleResponse)
async def update_rule(
    rule_id: int,
    update_data: RuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a rule"""
    service = RuleEngine(db)
    rule = service.get_rule(rule_id)
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    if rule.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Update fields manually
    if update_data.name is not None:
        rule.name = update_data.name
    if update_data.trigger_condition is not None:
        rule.trigger_condition = update_data.trigger_condition
    if update_data.action_config is not None:
        rule.action_config = update_data.action_config
    if update_data.requires_approval is not None:
        rule.requires_approval = update_data.requires_approval
    if update_data.mode is not None:
        rule.mode = update_data.mode
    if update_data.is_active is not None:
        rule.is_active = update_data.is_active
    if update_data.max_runs_per_day is not None:
        rule.max_runs_per_day = update_data.max_runs_per_day
    
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{rule_id}", status_code=204)
async def delete_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a rule"""
    service = RuleEngine(db)
    rule = service.get_rule(rule_id)
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    if rule.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    service.delete_rule(rule_id)
    return None


@router.post("/{rule_id}/toggle", response_model=RuleResponse)
async def toggle_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Toggle rule active state"""
    service = RuleEngine(db)
    rule = service.get_rule(rule_id)
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    if rule.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.toggle_rule(rule_id, not rule.is_active)


@router.get("/{rule_id}/logs", response_model=List[RuleLogResponse])
async def get_rule_logs(
    rule_id: int,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get logs for a specific rule"""
    service = RuleEngine(db)
    rule = service.get_rule(rule_id)
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    if rule.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return service.get_rule_logs(rule_id, limit)
