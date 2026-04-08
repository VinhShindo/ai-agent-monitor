import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.services.auth import get_current_user
from app.services.zalo_agent_router import zalo_agent_router
from app.services.zalo_group_service import zalo_group_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/zalo-agent", tags=["Zalo Agent"])


class ChatMessage(BaseModel):
    message: str
    group_id: Optional[int] = None


class GroupCreateRequest(BaseModel):
    course_name: str
    class_code: str
    course_code: Optional[str] = None
    description: Optional[str] = None


@router.post("/chat")
async def send_chat_message(
    request: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send a chat message to Zalo Agent
    Lecturer can control groups via chat
    """
    if current_user.role != "lecturer":
        raise HTTPException(status_code=403, detail="Chỉ giảng viên mới được sử dụng tính năng này")
    
    # Get lecturer ID
    from app.models.lecturer import Lecturer
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    # Process message
    result = await zalo_agent_router.process_message(
        db=db,
        lecturer_id=lecturer.id,
        message=request.message,
        group_id=request.group_id
    )
    
    return result


@router.post("/groups")
async def create_group(
    request: GroupCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new Zalo group for a class
    """
    if current_user.role != "lecturer":
        raise HTTPException(status_code=403, detail="Chỉ giảng viên mới được sử dụng tính năng này")
    
    from app.models.lecturer import Lecturer
    from app.models.academic import ClassAdmin
    
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    # Find class
    class_admin = db.query(ClassAdmin).filter(
        ClassAdmin.code.ilike(f"%{request.class_code}%")
    ).first()
    
    if not class_admin:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy lớp {request.class_code}")
    
    # Create group
    result = zalo_group_service.create_group_with_students(
        db=db,
        lecturer_id=lecturer.id,
        course_name=request.course_name,
        class_code=request.class_code,
        class_admin_id=class_admin.id,
        course_code=request.course_code,
        description=request.description
    )
    
    return {
        "success": True,
        "message": f"Đã tạo nhóm Zalo '{result['group'].name}' với {result['total_students']} sinh viên",
        "data": {
            "group_id": result["group"].id,
            "group_name": result["group"].name,
            "member_count": result["total_students"]
        }
    }


@router.get("/groups")
async def list_groups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all Zalo groups for the lecturer
    """
    if current_user.role != "lecturer":
        raise HTTPException(status_code=403, detail="Chỉ giảng viên mới được sử dụng tính năng này")
    
    from app.models.lecturer import Lecturer
    
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    groups = zalo_group_service.get_groups_by_lecturer(db, lecturer.id)
    
    return {
        "success": True,
        "data": [
            {
                "id": g.id,
                "name": g.name,
                "course_code": g.course_code,
                "class_code": g.class_code,
                "description": g.description,
                "is_active": g.is_active,
                "created_at": g.created_at.isoformat() if g.created_at else None
            }
            for g in groups
        ]
    }


@router.get("/groups/{group_id}")
async def get_group_info(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed info of a Zalo group
    """
    if current_user.role != "lecturer":
        raise HTTPException(status_code=403, detail="Chỉ giảng viên mới được sử dụng tính năng này")
    
    group = zalo_group_service.get_group_by_id(db, group_id)
    
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    
    # Verify ownership
    from app.models.lecturer import Lecturer
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    if group.lecturer_id != lecturer.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền truy cập nhóm này")
    
    members = zalo_group_service.get_group_members(db, group_id)
    
    return {
        "success": True,
        "data": {
            "id": group.id,
            "name": group.name,
            "course_code": group.course_code,
            "class_code": group.class_code,
            "description": group.description,
            "member_count": len(members),
            "members": [
                {
                    "id": m.id,
                    "student_id": m.student_id,
                    "student_code": m.student.student_code if m.student else None,
                    "student_name": m.student.user.full_name if m.student and m.student.user else None,
                    "role": m.role,
                    "joined_at": m.joined_at.isoformat() if m.joined_at else None
                }
                for m in members
            ]
        }
    }


@router.get("/events")
async def list_events(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List upcoming events across all groups
    """
    if current_user.role != "lecturer":
        raise HTTPException(status_code=403, detail="Chỉ giảng viên mới được sử dụng tính năng này")
    
    from app.models.lecturer import Lecturer
    
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    groups = zalo_group_service.get_groups_by_lecturer(db, lecturer.id)
    
    if not groups:
        return {
            "success": True,
            "data": [],
            "message": "Bạn chưa có nhóm Zalo nào"
        }
    
    from datetime import date
    from app.models.zalo_agent import ZaloEvent
    
    events = db.query(ZaloEvent).filter(
        ZaloEvent.group_id.in_([g.id for g in groups]),
        ZaloEvent.event_date >= date.today()
    ).order_by(ZaloEvent.event_date).all()
    
    return {
        "success": True,
        "data": [
            {
                "id": e.id,
                "title": e.title,
                "type": e.event_type,
                "date": str(e.event_date),
                "time": e.event_time,
                "description": e.description,
                "group_name": e.group.name if e.group else None
            }
            for e in events
        ]
    }


@router.post("/groups/{group_id}/send")
async def send_group_message(
    group_id: int,
    message: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send a message to a Zalo group
    """
    if current_user.role != "lecturer":
        raise HTTPException(status_code=403, detail="Chỉ giảng viên mới được sử dụng tính năng này")
    
    from app.models.lecturer import Lecturer
    
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    group = zalo_group_service.get_group_by_id(db, group_id)
    
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm")
    
    if group.lecturer_id != lecturer.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền gửi tin nhắn đến nhóm này")
    
    from app.services.zalo_group_service import zalo_group_service as zgs
    msg = zgs.store_message(
        db=db,
        group_id=group_id,
        sender_zalo_id="lecturer",
        sender_name=current_user.full_name,
        content=message
    )
    
    return {
        "success": True,
        "message": "Đã gửi tin nhắn đến nhóm",
        "data": {"message_id": msg.id}
    }


@router.get("/status")
async def get_agent_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get Zalo Agent status and overview
    """
    if current_user.role != "lecturer":
        raise HTTPException(status_code=403, detail="Chỉ giảng viên mới được sử dụng tính năng này")
    
    from app.models.lecturer import Lecturer
    
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    status = await zalo_agent_router.get_status(db, lecturer.id)
    
    return {
        "success": True,
        "data": status
    }