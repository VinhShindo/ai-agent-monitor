from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class DocumentBase(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    course_id: Optional[int] = None
    major_id: Optional[int] = None
    is_public: bool = True

class DocumentCreate(DocumentBase):
    tags: Optional[List[str]] = None

class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    is_public: Optional[bool] = None

class DocumentResponse(DocumentBase):
    id: int
    file_path: Optional[str]
    file_type: Optional[str]
    file_size: Optional[int]
    uploaded_by: Optional[int]
    vector_indexed: Optional[bool] = False
    index_status: Optional[str] = 'pending'
    created_at: datetime
    tags: List[str] = []
    
    class Config:
        from_attributes = True
