from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
from app.models.user import RoleEnum

class ChatMessage(BaseModel):
    message: str
    session_id: Optional[int] = None
    context: Optional[dict] = None
    preferred_agent: Optional[str] = None
    model_preference: Optional[str] = "fast"  # "fast" (Gemini) or "deep" (DeepSeek R1)
    image_attachments: Optional[List[dict]] = None

class AgentProfile(BaseModel):
    type: str
    display_name: str
    title: Optional[str] = None
    avatar: Optional[str] = None
    description: Optional[str] = None


class TaskSummary(BaseModel):
    """Summary info for tasks created by agent"""
    id: int
    task_type: str
    title: str
    status: str
    priority: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    response: str
    session_id: int
    agent_type: Optional[str] = None
    agent_profile: Optional[AgentProfile] = None
    system_profile: Optional[AgentProfile] = None
    routing_mode: Optional[str] = None
    suggestions: Optional[List[str]] = None
    tasks: Optional[List[TaskSummary]] = None  # Tasks created during this response


class ChatHistoryMessage(BaseModel):
    role: str
    content: str
    agent_type: Optional[str] = None
    agent_name: Optional[str] = None
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    session_id: int
    title: Optional[str] = None
    summary: Optional[str] = None
    messages: List[ChatHistoryMessage]


class ChatConversationItem(BaseModel):
    id: int
    title: str
    preview: Optional[str] = None
    summary: Optional[str] = None
    last_activity_at: Optional[datetime] = None


class ChatConversationList(BaseModel):
    conversations: List[ChatConversationItem]


class ChatConversationCreate(BaseModel):
    title: Optional[str] = None

class AdvisingSessionCreate(BaseModel):
    student_id: int
    topic: Optional[str] = None
    summary: Optional[str] = None

class AdvisingSessionResponse(BaseModel):
    id: int
    student_id: int
    student_code: Optional[str]
    student_name: Optional[str]
    advisor_id: Optional[int]
    advisor_name: Optional[str]
    session_type: Optional[str]
    topic: Optional[str]
    summary: Optional[str]
    status: str
    created_at: datetime
    closed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class NotificationResponse(BaseModel):
    id: int
    sender_name: Optional[str]
    title: str
    content: str
    notification_type: Optional[str]
    is_read: bool
    created_at: datetime
    recipient_count: Optional[int] = None
    
    class Config:
        from_attributes = True

class NotificationSendRequest(BaseModel):
    title: str
    content: str
    notification_type: str = "announcement"
    target_role: RoleEnum
    recipient_ids: Optional[List[int]] = None
    send_email: bool = False

class RiskAnalysisRequest(BaseModel):
    student_id: Optional[int] = None
    class_id: Optional[int] = None

class RiskAnalysisResponse(BaseModel):
    analysis: str
    risk_students: List[dict]
    recommendations: List[str]

class AIQueryRequest(BaseModel):
    query: str
    context: Optional[dict] = None

class AIQueryResponse(BaseModel):
    response: str
    data: Optional[dict] = None
