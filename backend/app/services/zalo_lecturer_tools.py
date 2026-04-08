"""
Zalo Tools for Lecturers - Công cụ quản lý nhóm Zalo cho giảng viên
"""
import logging
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from app.services.agent_tools import Tool, ToolParameter, ToolCategory

logger = logging.getLogger(__name__)


async def list_zalo_groups(db: Session, lecturer_id: int = None, **kwargs) -> Dict:
    """
    Lấy danh sách nhóm Zalo của giảng viên
    
    Args:
        db: Database session
        lecturer_id: ID giảng viên (tự động lấy từ context)
        
    Returns:
        Danh sách nhóm Zalo với thông tin chi tiết
    """
    # Auto-extract lecturer_id from context if not provided
    if lecturer_id is None:
        context = kwargs.get('context', {})
        user_info = context.get('user_info', {})
        lecturer_id = user_info.get('lecturer_id')
    
    if not lecturer_id:
        return {
            "success": False,
            "error": "Không tìm thấy thông tin giảng viên. Vui lòng đăng nhập lại."
        }
    
    logger.info(f"[list_zalo_groups] lecturer_id={lecturer_id}")
    
    try:
        from app.models.zalo_agent import ZaloGroup
        
        groups = db.query(ZaloGroup).filter(
            ZaloGroup.lecturer_id == lecturer_id,
            ZaloGroup.is_active == True
        ).all()
        
        if not groups:
            return {
                "success": True,
                "groups": [],
                "message": "Chưa có nhóm Zalo nào. Vui lòng tạo nhóm mới hoặc kết nối với nhóm hiện có."
            }
        
        group_list = []
        for group in groups:
            group_list.append({
                "id": group.id,
                "zalo_group_id": group.zalo_group_id,
                "name": group.name,
                "description": group.description,
                "course_code": group.course_code,
                "class_code": group.class_code,
                "member_count": len(group.members) if group.members else 0,
                "created_at": group.created_at.isoformat() if group.created_at else None
            })
        
        return {
            "success": True,
            "groups": group_list,
            "total": len(group_list),
            "message": f"Tìm thấy {len(group_list)} nhóm Zalo"
        }
        
    except Exception as e:
        logger.error(f"[list_zalo_groups] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi lấy danh sách nhóm: {str(e)}"
        }


async def send_zalo_group_message(
    db: Session,
    zalo_group_id: str,
    message: str,
    lecturer_id: int = None,
    **kwargs
) -> Dict:
    """
    Gửi tin nhắn đến nhóm Zalo
    
    Args:
        db: Database session
        zalo_group_id: ID nhóm Zalo
        message: Nội dung tin nhắn
        lecturer_id: ID giảng viên (tự động lấy từ context)
        
    Returns:
        Kết quả gửi tin nhắn
    """
    # Auto-extract lecturer_id from context if not provided
    if lecturer_id is None:
        context = kwargs.get('context', {})
        user_info = context.get('user_info', {})
        lecturer_id = user_info.get('lecturer_id')
    
    if not lecturer_id:
        return {
            "success": False,
            "error": "Không tìm thấy thông tin giảng viên"
        }
    
    logger.info(f"[send_zalo_group_message] zalo_group_id={zalo_group_id}, lecturer_id={lecturer_id}")
    
    try:
        from app.models.zalo_agent import ZaloGroup, ZaloMessage
        import subprocess
        import json
        
        # Verify group belongs to lecturer
        group = db.query(ZaloGroup).filter(
            ZaloGroup.zalo_group_id == zalo_group_id,
            ZaloGroup.lecturer_id == lecturer_id
        ).first()
        
        if not group:
            return {
                "success": False,
                "error": "Không tìm thấy nhóm Zalo hoặc bạn không có quyền truy cập"
            }
        
        # Send message via zalo-agent CLI
        cmd = [
            "zalo-agent",
            "send-message",
            "--group-id", zalo_group_id,
            "--message", message
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=30
        )
        
        if result.returncode == 0:
            # Save message to database
            zalo_msg = ZaloMessage(
                group_id=group.id,
                sender_name="AI Assistant",
                content=message,
                message_type="text",
                is_from_student=False
            )
            db.add(zalo_msg)
            db.commit()
            
            return {
                "success": True,
                "message": f"✅ Đã gửi tin nhắn đến nhóm '{group.name}'",
                "group_name": group.name,
                "sent_at": zalo_msg.created_at.isoformat()
            }
        else:
            error_msg = result.stderr or "Unknown error"
            return {
                "success": False,
                "error": f"Lỗi gửi tin nhắn: {error_msg}"
            }
            
    except Exception as e:
        logger.error(f"[send_zalo_group_message] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi gửi tin nhắn: {str(e)}"
        }


async def get_zalo_group_info(
    db: Session,
    zalo_group_id: str,
    lecturer_id: int = None,
    **kwargs
) -> Dict:
    """
    Lấy thông tin chi tiết nhóm Zalo
    
    Args:
        db: Database session
        zalo_group_id: ID nhóm Zalo
        lecturer_id: ID giảng viên (tự động lấy từ context)
        
    Returns:
        Thông tin chi tiết nhóm
    """
    # Auto-extract lecturer_id from context if not provided
    if lecturer_id is None:
        context = kwargs.get('context', {})
        user_info = context.get('user_info', {})
        lecturer_id = user_info.get('lecturer_id')
    
    if not lecturer_id:
        return {
            "success": False,
            "error": "Không tìm thấy thông tin giảng viên"
        }
    
    logger.info(f"[get_zalo_group_info] zalo_group_id={zalo_group_id}, lecturer_id={lecturer_id}")
    
    try:
        from app.models.zalo_agent import ZaloGroup, ZaloGroupMember
        
        group = db.query(ZaloGroup).filter(
            ZaloGroup.zalo_group_id == zalo_group_id,
            ZaloGroup.lecturer_id == lecturer_id
        ).first()
        
        if not group:
            return {
                "success": False,
                "error": "Không tìm thấy nhóm Zalo"
            }
        
        # Get members
        members = db.query(ZaloGroupMember).filter(
            ZaloGroupMember.group_id == group.id,
            ZaloGroupMember.is_active == True
        ).all()
        
        member_list = []
        for member in members:
            if member.student and member.student.user:
                member_list.append({
                    "name": member.student.user.full_name,
                    "student_code": member.student.student_code,
                    "role": member.role,
                    "joined_at": member.joined_at.isoformat() if member.joined_at else None
                })
        
        return {
            "success": True,
            "group": {
                "id": group.id,
                "zalo_group_id": group.zalo_group_id,
                "name": group.name,
                "description": group.description,
                "course_code": group.course_code,
                "class_code": group.class_code,
                "member_count": len(member_list),
                "members": member_list,
                "created_at": group.created_at.isoformat() if group.created_at else None
            }
        }
        
    except Exception as e:
        logger.error(f"[get_zalo_group_info] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi lấy thông tin nhóm: {str(e)}"
        }


async def schedule_zalo_reminder(
    db: Session,
    zalo_group_id: str,
    message: str,
    remind_at: str,
    lecturer_id: int = None,
    **kwargs
) -> Dict:
    """
    Lên lịch nhắc nhở tự động qua Zalo
    
    Args:
        db: Database session
        zalo_group_id: ID nhóm Zalo
        message: Nội dung nhắc nhở
        remind_at: Thời gian nhắc (ISO format)
        lecturer_id: ID giảng viên (tự động lấy từ context)
        
    Returns:
        Kết quả lên lịch
    """
    # Auto-extract lecturer_id from context if not provided
    if lecturer_id is None:
        context = kwargs.get('context', {})
        user_info = context.get('user_info', {})
        lecturer_id = user_info.get('lecturer_id')
    
    if not lecturer_id:
        return {
            "success": False,
            "error": "Không tìm thấy thông tin giảng viên"
        }
    
    logger.info(f"[schedule_zalo_reminder] zalo_group_id={zalo_group_id}, remind_at={remind_at}")
    
    try:
        from app.models.zalo_agent import ZaloGroup, ZaloReminder
        from datetime import datetime
        
        # Verify group
        group = db.query(ZaloGroup).filter(
            ZaloGroup.zalo_group_id == zalo_group_id,
            ZaloGroup.lecturer_id == lecturer_id
        ).first()
        
        if not group:
            return {
                "success": False,
                "error": "Không tìm thấy nhóm Zalo"
            }
        
        # Parse remind_at
        try:
            remind_time = datetime.fromisoformat(remind_at.replace('Z', '+00:00'))
        except:
            return {
                "success": False,
                "error": "Định dạng thời gian không hợp lệ. Vui lòng dùng ISO format (YYYY-MM-DDTHH:MM:SS)"
            }
        
        # Create reminder
        reminder = ZaloReminder(
            group_id=group.id,
            title="Nhắc nhở tự động",
            message=message,
            remind_at=remind_time,
            sent=False
        )
        db.add(reminder)
        db.commit()
        
        return {
            "success": True,
            "message": f"✅ Đã lên lịch nhắc nhở cho nhóm '{group.name}'",
            "reminder_id": reminder.id,
            "remind_at": remind_time.isoformat(),
            "group_name": group.name
        }
        
    except Exception as e:
        logger.error(f"[schedule_zalo_reminder] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi lên lịch: {str(e)}"
        }


# Tool definitions for registration
ZALO_LECTURER_TOOLS = [
    Tool(
        name="list_zalo_groups",
        description="""📱 Lấy danh sách nhóm Zalo của giảng viên.

QUAN TRỌNG: Tool này TỰ ĐỘNG lấy lecturer_id từ context. KHÔNG CẦN hỏi user về lecturer_id!

Dùng khi:
- User hỏi "danh sách nhóm Zalo", "list nhóm", "có bao nhiêu nhóm"
- Cần xem các nhóm Zalo hiện có
- Muốn biết thông tin nhóm

Cách dùng: Gọi tool KHÔNG CẦN tham số gì. lecturer_id sẽ tự động được lấy từ user đang đăng nhập.

Trả về: Danh sách nhóm với ID, tên, số thành viên

VÍ DỤ: User hỏi "Cho tôi danh sách nhóm Zalo" → GỌI NGAY list_zalo_groups() không cần tham số.""",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("lecturer_id", "number", "ID giảng viên (TỰ ĐỘNG - không cần truyền)", required=False)
        ],
        function=list_zalo_groups,
        returns="Danh sách nhóm Zalo",
        examples=["Cho tôi xem danh sách nhóm Zalo", "Tôi có bao nhiêu nhóm Zalo?", "List nhóm Zalo"]
    ),
    Tool(
        name="send_zalo_group_message",
        description="""💬 Gửi tin nhắn đến nhóm Zalo.

Dùng khi:
- Cần thông báo cho sinh viên trong nhóm
- Gửi nhắc nhở, deadline
- Chia sẻ thông tin quan trọng

Yêu cầu: Phải có zalo_group_id (lấy từ list_zalo_groups)

LƯU Ý: lecturer_id tự động lấy từ context, không cần truyền vào.""",
        category=ToolCategory.COMMUNICATION,
        parameters=[
            ToolParameter("zalo_group_id", "string", "ID nhóm Zalo", required=True),
            ToolParameter("message", "string", "Nội dung tin nhắn", required=True),
            ToolParameter("lecturer_id", "number", "ID giảng viên (tự động)", required=False)
        ],
        function=send_zalo_group_message,
        returns="Kết quả gửi tin nhắn",
        examples=["Gửi tin nhắn 'Nhắc nhở nộp bài tập' đến nhóm ABC"]
    ),
    Tool(
        name="get_zalo_group_info",
        description="""ℹ️ Lấy thông tin chi tiết nhóm Zalo.

Dùng khi:
- Cần xem thành viên trong nhóm
- Kiểm tra thông tin nhóm
- Xem số lượng thành viên

Trả về: Tên nhóm, danh sách thành viên, số lượng

LƯU Ý: lecturer_id tự động lấy từ context, không cần truyền vào.""",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("zalo_group_id", "string", "ID nhóm Zalo", required=True),
            ToolParameter("lecturer_id", "number", "ID giảng viên (tự động)", required=False)
        ],
        function=get_zalo_group_info,
        returns="Thông tin chi tiết nhóm",
        examples=["Cho tôi xem thông tin nhóm ABC", "Nhóm XYZ có bao nhiêu thành viên?"]
    ),
    Tool(
        name="schedule_zalo_reminder",
        description="""⏰ Lên lịch nhắc nhở tự động qua Zalo.

Dùng khi:
- Cần nhắc deadline trong tương lai
- Lên lịch thông báo tự động
- Nhắc nhở trước sự kiện

Yêu cầu: Thời gian nhắc (ISO format: YYYY-MM-DDTHH:MM:SS)

LƯU Ý: lecturer_id tự động lấy từ context, không cần truyền vào.""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("zalo_group_id", "string", "ID nhóm Zalo", required=True),
            ToolParameter("message", "string", "Nội dung nhắc nhở", required=True),
            ToolParameter("remind_at", "string", "Thời gian nhắc (ISO format)", required=True),
            ToolParameter("lecturer_id", "number", "ID giảng viên (tự động)", required=False)
        ],
        function=schedule_zalo_reminder,
        returns="Kết quả lên lịch",
        examples=["Lên lịch nhắc 'Nộp bài tập' vào ngày 2024-12-25 lúc 10:00"]
    ),
]
