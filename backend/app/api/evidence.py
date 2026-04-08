"""
Evidence API Router
Endpoints for viewing agent reasoning and evidence
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.evidence import EvidenceRecord, EvidenceType
from app.services.evidence_service import EvidenceService

router = APIRouter(prefix="/evidence", tags=["Evidence"])


# ============ Pydantic Schemas ============

class EvidenceResponse(BaseModel):
    id: int
    user_id: Optional[int]
    action_id: Optional[int]
    response_id: Optional[int]
    evidence_type: str
    source: str
    content: Dict
    summary: str
    confidence: float
    relevance: Optional[str]
    warnings: List[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ============ API Endpoints ============

@router.get("/", response_model=List[EvidenceResponse])
async def get_all_evidence(
    evidence_type: Optional[str] = Query(None, description="Filter by type"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get evidence records for current user"""
    service = EvidenceService(db)
    
    type_enum = EvidenceType(evidence_type) if evidence_type else None
    
    return service.get_user_evidence(
        user_id=current_user.id,
        evidence_type=type_enum,
        limit=limit,
        offset=offset,
    )


@router.get("/action/{action_id}", response_model=List[EvidenceResponse])
async def get_action_evidence(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get evidence supporting a specific action"""
    service = EvidenceService(db)
    
    # Check if user has access to this action (could add check via ActionService)
    # For now assuming if they have the ID, they can see evidence, 
    # but strictly we should check ownership.
    
    evidence_list = service.get_action_evidence(action_id)
    
    # Simple ownership check
    if evidence_list and evidence_list[0].user_id and evidence_list[0].user_id != current_user.id:
         raise HTTPException(status_code=403, detail="Not authorized")
         
    return evidence_list


@router.get("/response/{response_id}", response_model=List[EvidenceResponse])
async def get_response_evidence(
    response_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get evidence supporting a specific chat response"""
    service = EvidenceService(db)
    evidence_list = service.get_response_evidence(response_id)
    
    if evidence_list and evidence_list[0].user_id and evidence_list[0].user_id != current_user.id:
         raise HTTPException(status_code=403, detail="Not authorized")
         
    return evidence_list


@router.get("/{evidence_id}", response_model=EvidenceResponse)
async def get_evidence_detail(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific evidence record"""
    service = EvidenceService(db)
    evidence = service.get_evidence(evidence_id)
    
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")
        
    if evidence.user_id and evidence.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
        
    return evidence
