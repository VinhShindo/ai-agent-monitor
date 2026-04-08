import logging
from typing import Dict, Optional
from sqlalchemy.orm import Session

from app.services.intent_parser import intent_parser
from app.services.zalo_agent_executor import zalo_agent_executor

logger = logging.getLogger(__name__)


class ZaloAgentRouter:
    """
    Router for Zalo AI Agent
    Routes user messages to appropriate handler based on context
    """
    
    def __init__(self):
        pass
    
    async def process_message(
        self,
        db: Session,
        lecturer_id: int,
        message: str,
        group_id: Optional[int] = None,
        session_data: Optional[Dict] = None
    ) -> Dict:
        """
        Process a message from lecturer via chat
        
        Args:
            db: Database session
            lecturer_id: Lecturer ID
            message: User message
            group_id: Optional Zalo group ID
            session_data: Optional session context
        
        Returns:
            Dict with response and metadata
        """
        # Build session data
        if session_data is None:
            session_data = {}
        if group_id:
            session_data["group_id"] = group_id
        
        # First check: Is this a direct command?
        parsed = intent_parser.full_parse(message)
        intent = parsed["intent"]
        
        logger.info(f"ZaloAgentRouter: Processing message - intent={intent}")
        
        # Route to executor
        result = await zalo_agent_executor.execute(
            db=db,
            lecturer_id=lecturer_id,
            message=message,
            session_data=session_data
        )
        
        return {
            "success": result.get("success", False),
            "message": result.get("message", ""),
            "intent": intent,
            "data": result.get("data"),
            "session_data": session_data
        }
    
    async def process_group_message(
        self,
        db: Session,
        group_id: int,
        sender_zalo_id: str,
        sender_name: str,
        content: str,
        message_type: str = "text"
    ) -> Dict:
        """
        Process a message from Zalo group (from student)
        
        Args:
            db: Database session
            group_id: Zalo group ID
            sender_zalo_id: Zalo user ID
            sender_name: Sender name
            content: Message content
            message_type: Type of message
        
        Returns:
            Dict with response
        """
        from app.models.zalo_agent import ZaloGroup
        
        group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
        
        if not group or not group.is_active:
            return {
                "success": False,
                "message": "Nhóm không tồn tại hoặc không hoạt động."
            }
        
        # Store the message
        message = zalo_group_service.store_message(
            db=db,
            group_id=group_id,
            sender_zalo_id=sender_zalo_id,
            sender_name=sender_name,
            content=content,
            message_type=message_type
        )
        
        # Check if message contains schedule/event info
        if self._might_need_extraction(content):
            # For now, just acknowledge
            logger.info(f"Message might contain schedule info: {content[:50]}...")
        
        # Simple auto-reply for common queries
        reply = self._generate_auto_reply(content, group)
        
        if reply:
            # Store and would send via Zalo API
            zalo_group_service.store_message(
                db=db,
                group_id=group_id,
                sender_zalo_id="agent",
                sender_name="AI Agent",
                content=reply,
                message_type="text",
                is_from_student=False
            )
        
        return {
            "success": True,
            "message": "Tin nhắn đã được xử lý.",
            "auto_reply": reply is not None,
            "stored": True
        }
    
    def _might_need_extraction(self, content: str) -> bool:
        """Check if content might contain schedule/deadline info"""
        keywords = [
            "lịch", "lich", "deadline", "hạn", "han", "thi", "exam",
            "nộp", "nop", "submit", "tuần", "tuan", "ngày", "ngay",
            "thứ", "thu", "phòng", "phong", "tiết", "tiet", "kỳ",
            "giữa kỳ", "cuối kỳ", "final", "midterm"
        ]
        content_lower = content.lower()
        return any(kw in content_lower for kw in keywords)
    
    def _generate_auto_reply(self, content: str, group) -> Optional[str]:
        """Generate auto-reply for common queries"""
        content_lower = content.lower()
        
        # Greeting
        if any(kw in content_lower for kw in ["xin chào", "chào", "hello", "hi", "alo"]):
            return f"Xin chào! Nhóm {group.name} đang hoạt động. Bạn có thể đặt câu hỏi về lịch học, deadline hoặc liên hệ giảng viên."
        
        # Help
        if any(kw in content_lower for kw in ["giúp", "help", "hướng dẫn"]):
            return """📖 Hướng dẫn:
- Xem lịch học: "lịch học", "xem lịch"
- Xem deadline: "deadline", "xem hạn nộp"
- Liên hệ giảng viên: nhắn tin trực tiếp

Bot sẽ tự động ghi nhớ lịch học và deadline từ tin nhắn!"""
        
        return None
    
    async def get_status(
        self,
        db: Session,
        lecturer_id: int
    ) -> Dict:
        """Get agent status for a lecturer"""
        from app.models.zalo_agent import ZaloGroup, ZaloEvent
        from datetime import date
        
        groups = db.query(ZaloGroup).filter(
            ZaloGroup.lecturer_id == lecturer_id,
            ZaloGroup.is_active == True
        ).all()
        
        upcoming_events = db.query(ZaloEvent).filter(
            ZaloEvent.group_id.in_([g.id for g in groups]),
            ZaloEvent.event_date >= date.today()
        ).order_by(ZaloEvent.event_date).limit(10).all()
        
        return {
            "active_groups": len(groups),
            "upcoming_events": [
                {
                    "group": db.query(ZaloGroup).filter(ZaloGroup.id == e.group_id).first().name,
                    "title": e.title,
                    "date": str(e.event_date),
                    "time": e.event_time
                }
                for e in upcoming_events
            ],
            "total_groups": len(groups),
            "total_events": len(upcoming_events)
        }


zalo_agent_router = ZaloAgentRouter()