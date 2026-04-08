from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy import Text, cast, desc, func, or_
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.database import get_db
from app.models.user import User, Role
from app.models.student import Student
from app.models.lecturer import Lecturer
from app.models.task import Task
from app.schemas.user import UserCreate, UserResponse, UserUpdate, RoleCreate, RoleResponse, UserListResponse
from app.services.auth import get_admin_user, get_password_hash

router = APIRouter(prefix="/admin", tags=["Admin"])


def _agentic_task_filter(db: Session):
    """Match tasks marked for autonomous/agentic execution across DB engines."""
    if db.bind and db.bind.dialect.name == "postgresql":
        extra_data_jsonb = cast(Task.extra_data, JSONB)
        return or_(
            extra_data_jsonb.contains({"auto_execute": True}),
            extra_data_jsonb.contains({"agentic_mode": True}),
            extra_data_jsonb.has_key("agent_trace"),
            extra_data_jsonb.has_key("agent_thoughts"),
        )

    return or_(
        cast(Task.extra_data, Text).contains('"auto_execute": true'),
        cast(Task.extra_data, Text).contains('"agentic_mode": true'),
        cast(Task.extra_data, Text).contains('"agent_trace"'),
        cast(Task.extra_data, Text).contains('"agent_thoughts"'),
    )

# ============ USERS ============
@router.get("/users", response_model=UserListResponse)
async def list_users(
    role_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    q: Optional[str] = Query(default=None, description="Search by full name or email"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    query = db.query(User)
    if role_id:
        query = query.filter(User.role_id == role_id)
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    if q:
        q_like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(q_like),
                User.email.ilike(q_like),
            )
        )

    total = query.count()
    items = (
        query
        .options(joinedload(User.role))
        .order_by(User.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }

@router.post("/users", response_model=UserResponse)
async def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(400, "Email already exists")
    
    user = User(
        email=data.email,
        full_name=data.full_name,
        phone=data.phone,
        hashed_password=get_password_hash(data.password),
        role_id=data.role_id
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.get("/users/{id}", response_model=UserResponse)
async def get_user(id: int, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(404, "User not found")
    return user

@router.put("/users/{id}", response_model=UserResponse)
async def update_user(
    id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(404, "User not found")
    
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user

@router.delete("/users/{id}")
async def delete_user(id: int, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_active = False
    db.commit()
    return {"message": "User deactivated"}

# ============ ROLES ============
@router.get("/roles", response_model=List[RoleResponse])
async def list_roles(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return db.query(Role).all()

@router.post("/roles", response_model=RoleResponse)
async def create_role(data: RoleCreate, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    existing = db.query(Role).filter(Role.name == data.name).first()
    if existing:
        raise HTTPException(400, "Role already exists")
    role = Role(**data.model_dump())
    db.add(role)
    db.commit()
    db.refresh(role)
    return role

@router.put("/roles/{id}", response_model=RoleResponse)
async def update_role(id: int, data: RoleCreate, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    role = db.query(Role).filter(Role.id == id).first()
    if not role:
        raise HTTPException(404, "Role not found")
    role.name = data.name
    role.description = data.description
    db.commit()
    db.refresh(role)
    return role

@router.delete("/roles/{id}")
async def delete_role(id: int, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    role = db.query(Role).filter(Role.id == id).first()
    if not role:
        raise HTTPException(404, "Role not found")
    if db.query(User).filter(User.role_id == id).count() > 0:
        raise HTTPException(400, "Cannot delete role with existing users")
    db.delete(role)
    db.commit()
    return {"message": "Role deleted"}

# ============ SYSTEM CONFIG ============
_system_config = {
    "app_name": "Student Advisor System",
    "maintenance_mode": False,
    "max_enrollments_per_term": 8,
    "registration_enabled": True,
    "ai_enabled": True
}

@router.get("/system-config")
async def get_system_config(_: User = Depends(get_admin_user)):
    return _system_config

@router.put("/system-config")
async def update_system_config(config: dict, _: User = Depends(get_admin_user)):
    global _system_config
    _system_config.update(config)
    return _system_config

# ============ DATA IMPORT ============
@router.post("/data-import")
async def import_data(
    import_type: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    # TODO: Implement actual import logic for CSV/Excel files
    return {
        "message": f"Import {import_type} started",
        "filename": file.filename,
        "status": "processing"
    }

# ============ VECTOR INDEX (for RAG) ============
_vector_indexes = []

@router.get("/vector-index")
async def list_vector_indexes(_: User = Depends(get_admin_user)):
    return {
        "indexes": _vector_indexes,
        "total": len(_vector_indexes)
    }

@router.post("/vector-index/sync")
async def sync_vector_index(index_name: Optional[str] = None, _: User = Depends(get_admin_user)):
    # TODO: Implement actual vector index sync
    return {
        "message": "Vector index sync started",
        "index": index_name or "all",
        "status": "processing"
    }

# ============ AI LOGS ============
@router.get("/ai-logs")
async def get_ai_logs(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    from app.models.conversation import ConversationMessage, ConversationSession

    # Total count of assistant (AI) messages
    total_q = (
        db.query(ConversationMessage)
        .join(ConversationSession, ConversationMessage.conversation_id == ConversationSession.id)
        .filter(
            ConversationMessage.role == "assistant",
            ConversationMessage.agent_type.isnot(None),
        )
    )
    total = total_q.count()

    messages = (
        total_q
        .order_by(ConversationMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    logs = []
    for msg in messages:
        # Find the preceding user message in same conversation for the "query"
        user_msg = (
            db.query(ConversationMessage)
            .filter(
                ConversationMessage.conversation_id == msg.conversation_id,
                ConversationMessage.role == "user",
                ConversationMessage.id < msg.id,
            )
            .order_by(ConversationMessage.id.desc())
            .first()
        )
        session = db.query(ConversationSession).filter(ConversationSession.id == msg.conversation_id).first()
        logs.append({
            "id": msg.id,
            "user_id": session.user_id if session else 0,
            "session_id": msg.conversation_id,
            "agent_type": msg.agent_type or "advisor",
            "query": (user_msg.content[:300] if user_msg else "—"),
            "response": msg.content[:500],
            "created_at": msg.created_at.isoformat(),
        })

    return {
        "logs": logs,
        "total": total,
        "limit": limit,
        "offset": offset,
    }

# ============ MONITORING ============
import asyncio
from typing import Deque
from collections import deque
from datetime import datetime
import psutil
from app.routers.notifications import notification_manager

# Lưu trữ lịch sử monitoring (60 điểm x 5s = 5 phút)
_monitoring_history: Deque[dict] = deque(maxlen=60)

async def collect_monitoring_history_task():
    """Background task để thu thập dữ liệu cho biểu đồ"""
    while True:
        try:
            # interval=None takes reading since last call (non-blocking)
            cpu_pct = psutil.cpu_percent(interval=None)
            ram_pct = psutil.virtual_memory().percent
            disk_pct = psutil.disk_usage("/").percent
            online_count = len(notification_manager.active) if hasattr(notification_manager, 'active') else 0
            
            _monitoring_history.append({
                "time": datetime.now().strftime("%H:%M:%S"),
                "cpu": float(cpu_pct),
                "ram": float(ram_pct),
                "disk": float(disk_pct),
                "userOnline": int(online_count)
            })
        except Exception:
            pass
        await asyncio.sleep(5)

@router.get("/monitoring")
async def get_monitoring(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    # Real system resource usage via psutil
    try:
        cpu_pct = psutil.cpu_percent(interval=0.1)
        ram_pct = psutil.virtual_memory().percent
        disk_pct = psutil.disk_usage("/").percent
    except Exception:
        cpu_pct = None
        ram_pct = None
        disk_pct = None

    # Get active online users from WebSocket connections
    online_count = len(notification_manager.active) if hasattr(notification_manager, 'active') else 0

    return {
        "status": "healthy",
        "database": "connected",
        "users_count": db.query(User).count(),
        "students_count": db.query(Student).count(),
        "lecturers_count": db.query(Lecturer).count(),
        "online_users": online_count,
        "uptime": "N/A",
        "memory_usage": f"{ram_pct:.1f}" if ram_pct is not None else "N/A",
        "cpu_usage": f"{cpu_pct:.1f}" if cpu_pct is not None else "N/A",
        "disk_usage": f"{disk_pct:.1f}" if disk_pct is not None else "N/A",
        "history": list(_monitoring_history)
    }

# ============ AGENT MONITORING ============
@router.get("/agent-missions")
async def get_agent_missions(
    limit: int = Query(20),
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """
    Theo dõi các Sứ mệnh (Missions) của Agent đang thực hiện tự động
    """
    from app.models.task import TaskStatus
    agentic_filter = _agentic_task_filter(db)
    
    # Lọc các task có đánh dấu là tự động thực thi hoặc thuộc chế độ agentic
    # Sử dụng chuỗi JSON để tương thích tốt hơn với SQLite/Postgres
    query = db.query(Task).filter(
        agentic_filter
    )
    
    if status:
        query = query.filter(Task.status == status)
    
    total = query.count()
    tasks = query.order_by(desc(Task.updated_at)).limit(limit).all()
    
    missions = []
    for t in tasks:
        # Extract thoughts from extra_data if available
        thoughts = t.extra_data.get("agent_thoughts", []) if t.extra_data else []
        trace = t.extra_data.get("agent_trace", {}) if t.extra_data else {}
        
        missions.append({
            "id": t.id,
            "title": t.title,
            "task_type": t.task_type.value,
            "status": t.status.value,
            "priority": t.priority.value,
            "student_name": t.student.user.full_name if t.student and t.student.user else "System",
            "created_at": t.created_at.isoformat(),
            "updated_at": t.updated_at.isoformat(),
            "thoughts_count": len(thoughts),
            "latest_thought": thoughts[-1]["thought"] if thoughts else None,
            "tools_used": t.tools_used or [],
            "result_preview": t.result[:200] if t.result else None,
            "has_trace": bool(trace)
        })
        
    return {
        "missions": missions,
        "total": total,
        "stats": {
            "active": db.query(Task).filter(
                Task.status.in_([TaskStatus.OPEN, TaskStatus.COLLECTING_CONTEXT, TaskStatus.PLANNING, TaskStatus.ACTING, TaskStatus.WAITING_APPROVAL]), 
                agentic_filter
            ).count(),
            "completed": db.query(Task).filter(
                Task.status.in_([TaskStatus.DONE, TaskStatus.FOLLOW_UP]), 
                agentic_filter
            ).count(),
            "failed": db.query(Task).filter(
                Task.status == TaskStatus.FAILED, 
                agentic_filter
            ).count(),
        }
    }

@router.get("/agent-missions/{task_id}/thoughts")
async def get_mission_thoughts(
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """
    Lấy chi tiết luồng suy nghĩ (Thoughts) của một sứ mệnh cụ thể
    """
    from app.models.task import Task
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Mission not found")
        
    thoughts = task.extra_data.get("agent_thoughts", []) if task.extra_data else []
    trace = task.extra_data.get("agent_trace", {}) if task.extra_data else {}
    
    return {
        "task_id": task.id,
        "title": task.title,
        "thoughts": thoughts,
        "trace": trace,
        "result": task.result,
        "status": task.status.value
    }

# ============ AI SETTINGS ============
from pydantic import BaseModel

class AISettingsUpdate(BaseModel):
    active_platform: Optional[str] = None
    api_keys: Optional[List[str]] = None
    fast_model: Optional[str] = None
    deep_model: Optional[str] = None
    fast_fallbacks: Optional[List[str]] = None
    deep_fallbacks: Optional[List[str]] = None

# Platform definitions with their available models
AI_PLATFORMS = {
    "openrouter": {
        "name": "OpenRouter",
        "description": "Truy cập 300+ models AI (nhiều models miễn phí)",
        "base_url": "https://openrouter.ai/api/v1",
        "key_prefix": "sk-or-",
        "docs_url": "https://openrouter.ai/keys",
        "models": {
            "free": [
                {"id": "meta-llama/llama-3.3-70b-instruct:free", "name": "Llama 3.3 70B", "provider": "Meta", "tier": "fast"},
                {"id": "qwen/qwen3-4b:free", "name": "Qwen3 4B", "provider": "Alibaba", "tier": "fast"},
                {"id": "qwen/qwen3-30b-a3b:free", "name": "Qwen3 30B", "provider": "Alibaba", "tier": "fast"},
                {"id": "meta-llama/llama-4-scout:free", "name": "Llama 4 Scout", "provider": "Meta", "tier": "fast"},
                {"id": "google/gemma-3-27b-it:free", "name": "Gemma 3 27B", "provider": "Google", "tier": "fast"},
                {"id": "mistralai/mistral-small-3.1-24b-instruct:free", "name": "Mistral Small 3.1", "provider": "Mistral", "tier": "fast"},
                {"id": "nvidia/llama-3.1-nemotron-nano-8b-v1:free", "name": "Nemotron Nano 8B", "provider": "NVIDIA", "tier": "fast"},
                {"id": "deepseek/deepseek-r1-0528:free", "name": "DeepSeek R1", "provider": "DeepSeek", "tier": "deep"},
                {"id": "openrouter/auto", "name": "Auto (tự chọn model)", "provider": "OpenRouter", "tier": "fast"},
            ],
            "paid": [
                {"id": "openai/gpt-4o", "name": "GPT-4o", "provider": "OpenAI", "tier": "fast"},
                {"id": "openai/gpt-4o-mini", "name": "GPT-4o Mini", "provider": "OpenAI", "tier": "fast"},
                {"id": "anthropic/claude-sonnet-4", "name": "Claude Sonnet 4", "provider": "Anthropic", "tier": "deep"},
                {"id": "google/gemini-2.5-flash-preview", "name": "Gemini 2.5 Flash", "provider": "Google", "tier": "fast"},
                {"id": "deepseek/deepseek-chat", "name": "DeepSeek V3", "provider": "DeepSeek", "tier": "fast"},
            ]
        }
    },
    "hybrid": {
        "name": "Hybrid (Groq + OpenRouter)",
        "description": "Kết hợp sức mạnh cả 2 nền tảng - Tự động định tuyến thông minh",
        "base_url": "DYNAMIC", # Handled by service
        "key_prefix": "gsk_ hoặc sk-or-",
        "docs_url": "https://console.groq.com/keys",
        "models": {
            "free": [
                {"id": "llama-3.1-8b-instant", "name": "Llama 3.1 8B (Groq)", "provider": "Meta", "tier": "fast"},
                {"id": "llama-3.3-70b-versatile", "name": "Llama 3.3 70B (Groq)", "provider": "Meta", "tier": "fast"},
                {"id": "google/gemini-2.0-flash-exp:free", "name": "Gemini 2.0 Flash (OpenRouter)", "provider": "Google", "tier": "fast"},
                {"id": "mistralai/mistral-7b-instruct:free", "name": "Mistral 7B (OpenRouter)", "provider": "Mistral", "tier": "fast"},
                {"id": "deepseek-r1-distill-llama-70b", "name": "DeepSeek R1 Distill (Groq)", "provider": "Groq", "tier": "deep"},
                {"id": "deepseek/deepseek-r1:free", "name": "DeepSeek R1 (OpenRouter)", "provider": "DeepSeek", "tier": "deep"},
            ],
            "paid": [
                 {"id": "anthropic/claude-3.5-sonnet", "name": "Claude 3.5 Sonnet", "provider": "Anthropic", "tier": "deep"},
                 {"id": "openai/gpt-4o", "name": "GPT-4o", "provider": "OpenAI", "tier": "deep"},
            ]
        }
    },
    "groq": {
        "name": "Groq",
        "description": "Inference siêu nhanh, miễn phí giới hạn",
        "base_url": "https://api.groq.com/openai/v1",
        "key_prefix": "gsk_",
        "docs_url": "https://console.groq.com/keys",
        "models": {
            "free": [
                {"id": "llama-3.1-8b-instant", "name": "Llama 3.1 8B", "provider": "Meta", "tier": "fast"},
                {"id": "llama-3.3-70b-versatile", "name": "Llama 3.3 70B", "provider": "Meta", "tier": "fast"},
                {"id": "gemma2-9b-it", "name": "Gemma 2 9B", "provider": "Google", "tier": "fast"},
                {"id": "mixtral-8x7b-32768", "name": "Mixtral 8x7B", "provider": "Mistral", "tier": "fast"},
                {"id": "deepseek-r1-distill-llama-70b", "name": "DeepSeek R1 Distill (70B)", "provider": "Groq", "tier": "deep"},
            ],
            "paid": []
        }
    },
}


@router.get("/ai-settings")
async def get_ai_settings(_: User = Depends(get_admin_user)):
    """Lấy cấu hình AI hiện tại (từ DB)"""
    from app.services.openrouter_ai import openrouter_service
    from app.database import SessionLocal
    from app.models.ai_config import AIConfig
    
    # Mask API keys for security (show only last 8 chars)
    masked_keys = []
    masked_details = []
    for key in openrouter_service.api_keys:
        if len(key) > 12:
            masked = f"{'•' * (len(key) - 8)}{key[-8:]}"
        else:
            masked = "•" * len(key)
        
        masked_keys.append(masked)
        provider = "Groq" if key.startswith("gsk_") else "OpenRouter" if key.startswith("sk-or-") else "Unknown"
        masked_details.append({"masked": masked, "provider": provider})
    
    # Read active_platform from DB
    active_platform = "openrouter"
    updated_at = None
    db = SessionLocal()
    try:
        config = db.query(AIConfig).filter(AIConfig.id == 1).first()
        if config:
            active_platform = config.active_platform or "openrouter"
            updated_at = config.updated_at.isoformat() if config.updated_at else None
    finally:
        db.close()
    
    return {
        "active_platform": active_platform,
        "platforms": AI_PLATFORMS,
        "current_config": {
            "api_keys_count": len(openrouter_service.api_keys),
            "api_keys_masked": masked_keys,
            "api_keys_details": masked_details,
            "fast_model": openrouter_service.models.get("fast", ""),
            "deep_model": openrouter_service.models.get("deep", ""),
            "fast_fallbacks": openrouter_service.fallback_models.get("fast", []),
            "deep_fallbacks": openrouter_service.fallback_models.get("deep", []),
            "total_requests_made": openrouter_service._key_index,
            "updated_at": updated_at,
        }
    }


@router.put("/ai-settings")
async def update_ai_settings(data: AISettingsUpdate, _: User = Depends(get_admin_user)):
    """Cập nhật cấu hình AI (lưu vào DB, có hiệu lực ngay)"""
    from app.services.openrouter_ai import openrouter_service
    
    # Build update dict
    update_data = {}
    changes = []
    
    if data.api_keys is not None:
        valid_keys = [k.strip() for k in data.api_keys if k.strip()]
        if valid_keys:
            # Append to existing keys instead of replacing (since Frontend sends only new keys)
            current_keys = openrouter_service.api_keys
            new_unique = [k for k in valid_keys if k not in current_keys]
            
            if new_unique:
                merged = current_keys + new_unique
                update_data["api_keys"] = merged
                changes.append(f"API keys: Added {len(new_unique)} keys (Total {len(merged)})")
            else:
                # If keys already exist, ensure we don't accidentally wipe them if logic changes
                # But here we just skip updating if no new keys
                pass
    
    if data.fast_model:
        update_data["fast_model"] = data.fast_model
        changes.append(f"Fast model: {data.fast_model}")
    
    if data.deep_model:
        update_data["deep_model"] = data.deep_model
        changes.append(f"Deep model: {data.deep_model}")
    
    if data.fast_fallbacks is not None:
        update_data["fast_fallbacks"] = data.fast_fallbacks
        changes.append(f"Fast fallbacks: {len(data.fast_fallbacks)} models")
    
    if data.deep_fallbacks is not None:
        update_data["deep_fallbacks"] = data.deep_fallbacks
        changes.append(f"Deep fallbacks: {len(data.deep_fallbacks)} models")
    
    if data.active_platform:
        update_data["active_platform"] = data.active_platform
        changes.append(f"Platform: {data.active_platform}")
    
    update_data["updated_by"] = "admin"
    
    # Apply to service + persist to DB
    success = openrouter_service.apply_config(update_data)
    
    if not success:
        raise HTTPException(500, "Không thể lưu cấu hình vào database")
    
    return {
        "success": True,
        "changes": changes,
        "message": f"Đã lưu {len(changes)} thay đổi vào database (có hiệu lực ngay)"
    }


@router.post("/ai-settings/test-key")
async def test_ai_key(
    data: dict,
    _: User = Depends(get_admin_user)
):
    """Test API key bằng cách gọi thử"""
    import httpx
    
    api_key = data.get("api_key", "")
    platform = data.get("platform", "openrouter")
    
    if not api_key:
        raise HTTPException(400, "API key is required")
    
    platform_info = AI_PLATFORMS.get(platform)
    if not platform_info:
        raise HTTPException(400, f"Unknown platform: {platform}")
    
    base_url = platform_info["base_url"]
    
    try:
        if platform == "gemini":
            # Gemini uses different API format
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    f"{base_url}/models?key={api_key}"
                )
                if resp.status_code == 200:
                    models = resp.json().get("models", [])
                    return {"valid": True, "message": f"Key hợp lệ! Truy cập được {len(models)} models"}
                else:
                    return {"valid": False, "message": f"Key không hợp lệ (HTTP {resp.status_code})"}
        else:
            # OpenAI-compatible API (OpenRouter, Groq)
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            test_model = platform_info["models"]["free"][0]["id"] if platform_info["models"]["free"] else "gpt-3.5-turbo"
            
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json={
                        "model": test_model,
                        "messages": [{"role": "user", "content": "test"}],
                        "max_tokens": 1
                    }
                )
                if resp.status_code == 200:
                    return {"valid": True, "message": "Key hợp lệ! ✅"}
                elif resp.status_code == 401:
                    return {"valid": False, "message": "Key không hợp lệ hoặc hết hạn ❌"}
                elif resp.status_code == 429:
                    return {"valid": True, "message": "Key hợp lệ nhưng đang bị rate limit ⚠️"}
                else:
                    body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
                    err = body.get("error", {}).get("message", resp.text[:100])
                    return {"valid": False, "message": f"Lỗi: {err}"}
    
    except httpx.TimeoutException:
        return {"valid": False, "message": "Timeout - không kết nối được đến server"}
    except Exception as e:
        return {"valid": False, "message": f"Lỗi: {str(e)[:100]}"}
