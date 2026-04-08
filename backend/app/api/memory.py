"""
Memory API Router
Endpoints for managing agent memories
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.agent_memory import AgentMemory, MemoryType, MemorySource
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/memory", tags=["Memory"])


# ============ Pydantic Schemas ============

class MemoryCreate(BaseModel):
    key: str = Field(..., min_length=1, max_length=255)
    value: Dict = Field(..., description="JSON content of the memory")
    memory_type: MemoryType = MemoryType.FACT
    source: MemorySource = MemorySource.USER_INPUT
    confidence: float = Field(1.0, ge=0.0, le=1.0)
    is_editable: bool = True
    expires_at: Optional[datetime] = None
    context: Optional[dict] = None
    tags: Optional[List[str]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "key": "study_time_preference",
                "value": {"preferred_time": "morning", "hours": [8, 9, 10, 11]},
                "memory_type": "preference",
                "source": "user_input",
                "tags": ["schedule", "study_habit"],
            }
        }


class MemoryUpdate(BaseModel):
    value: Optional[Dict] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_editable: Optional[bool] = None


class MemoryResponse(BaseModel):
    id: int
    user_id: int
    memory_type: str
    key: str
    value: Dict
    source: str
    confidence: float
    is_editable: bool
    is_active: bool
    usage_count: int
    last_used_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ============ API Endpoints ============

@router.post("/", response_model=MemoryResponse, status_code=201)
async def create_memory(
    memory_data: MemoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create or update a memory"""
    service = MemoryService(db)
    
    memory = service.create_memory(
        user_id=current_user.id,
        key=memory_data.key,
        value=memory_data.value,
        memory_type=memory_data.memory_type,
        source=memory_data.source,
        confidence=memory_data.confidence,
        is_editable=memory_data.is_editable,
        expires_at=memory_data.expires_at,
        context=memory_data.context,
        tags=memory_data.tags,
    )
    return memory


@router.get("/", response_model=List[MemoryResponse])
async def get_memories(
    memory_type: Optional[str] = Query(None, description="Filter by type"),
    source: Optional[str] = Query(None, description="Filter by source"),
    search: Optional[str] = Query(None, description="Search term"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user's memories"""
    service = MemoryService(db)
    
    type_enum = MemoryType(memory_type) if memory_type else None
    source_enum = MemorySource(source) if source else None
    
    return service.get_user_memories(
        user_id=current_user.id,
        memory_type=type_enum,
        source=source_enum,
        search_query=search,
        limit=limit,
        offset=offset,
    )


@router.get("/relevant", response_model=List[MemoryResponse])
async def get_relevant_memories(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Search relevant memories (vector search in future)"""
    service = MemoryService(db)
    return service.search_memories(current_user.id, q, limit)


@router.get("/{memory_id}", response_model=MemoryResponse)
async def get_memory(
    memory_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific memory"""
    service = MemoryService(db)
    memory = service.get_memory(memory_id)
    
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    
    if memory.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return memory


@router.patch("/{memory_id}", response_model=MemoryResponse)
async def update_memory(
    memory_id: int,
    update_data: MemoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a memory"""
    service = MemoryService(db)
    memory = service.get_memory(memory_id)
    
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    
    if memory.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if not memory.is_editable:
        raise HTTPException(status_code=400, detail="This memory is not editable")
    
    updated = service.update_memory(
        memory_id=memory_id,
        value=update_data.value,
        confidence=update_data.confidence,
        is_editable=update_data.is_editable,
    )
    return updated


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(
    memory_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Forget/Deactivate a memory"""
    service = MemoryService(db)
    memory = service.get_memory(memory_id)
    
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    
    if memory.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if not memory.is_editable:
        raise HTTPException(status_code=400, detail="This memory cannot be forgotten")
    
    service.delete_memory(memory_id)
    return None
