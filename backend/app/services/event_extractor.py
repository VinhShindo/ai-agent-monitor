"""
AI Service for extracting events/deadlines from chat messages
Uses Gemini AI to intelligently parse Vietnamese text for dates, times, and event information
"""
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
from sqlalchemy.orm import Session

from app.services.gemini_ai import gemini_service
from app.models.zalo_agent import ZaloMessage, ZaloEvent, ZaloGroup

logger = logging.getLogger(__name__)


class EventExtractor:
    """Extract events and deadlines from chat messages using AI"""
    
    def __init__(self):
        self.event_keywords = [
            'deadline', 'hạn', 'nộp', 'thi', 'kiểm tra', 'họp', 'lịch',
            'ngày', 'giờ', 'buổi', 'cuộc họp', 'bài tập', 'dự án',
            'thuyết trình', 'báo cáo', 'seminar', 'workshop'
        ]
    
    def contains_event_keywords(self, text: str) -> bool:
        """Check if message contains event-related keywords"""
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in self.event_keywords)
    
    async def extract_events_from_message(
        self, 
        message: str, 
        context_messages: List[str] = None
    ) -> List[Dict]:
        """
        Extract event information from a message using AI
        
        Returns list of events with:
        - title: str
        - event_type: str (schedule/deadline/exam/meeting)
        - event_date: str (YYYY-MM-DD)
        - event_time: str (HH:MM) optional
        - description: str
        - confidence: float (0-1)
        """
        
        # Quick filter - skip if no event keywords
        if not self.contains_event_keywords(message):
            return []
        
        # Build context
        context = ""
        if context_messages:
            context = "\n".join(context_messages[-5:])  # Last 5 messages for context
        
        context_section = f"NGỮ CẢNH (tin nhắn trước):\n{context}" if context else ""

        # Create AI prompt
        prompt = f"""Bạn là trợ lý AI chuyên trích xuất thông tin lịch hẹn, deadline từ tin nhắn tiếng Việt.

Phân tích tin nhắn sau và trích xuất TẤT CẢ các sự kiện, lịch hẹn, deadline:

TIN NHẮN:
{message}

{context_section}

NGÀY HÔM NAY: {datetime.now().strftime('%d/%m/%Y')}

YÊU CẦU:
1. Trích xuất TẤT CẢ thông tin về:
   - Deadline nộp bài
   - Lịch thi, kiểm tra
   - Cuộc họp, buổi học
   - Sự kiện, hoạt động
   
2. Xác định:
   - Tiêu đề sự kiện (ngắn gọn, rõ ràng)
   - Loại: schedule (lịch học), deadline (hạn nộp), exam (thi), meeting (họp)
   - Ngày (định dạng YYYY-MM-DD)
   - Giờ (định dạng HH:MM, nếu có)
   - Mô tả chi tiết
   - Độ tin cậy (0.0-1.0)

3. Xử lý ngày thông minh:
   - "mai" = ngày mai
   - "tuần sau" = +7 ngày
   - "thứ 2" = thứ 2 tuần này hoặc tuần sau
   - "cuối tháng" = ngày cuối tháng này
   - "15/3" = 15/3 năm nay

TRẢ VỀ JSON (nếu không có sự kiện, trả về mảng rỗng []):
[
  {{
    "title": "Nộp bài tập lớn",
    "event_type": "deadline",
    "event_date": "2026-03-25",
    "event_time": "23:59",
    "description": "Nộp bài tập lớn môn Lập trình IoT",
    "confidence": 0.95
  }}
]

CHỈ TRẢ VỀ JSON, KHÔNG GIẢI THÍCH THÊM."""

        try:
            # Call Gemini AI
            response = await gemini_service.generate_content(prompt)
            
            # Parse JSON response
            import json
            # Extract JSON from response (might have markdown code blocks)
            json_str = response.strip()
            if json_str.startswith("```"):
                # Remove markdown code blocks
                json_str = re.sub(r'^```(?:json)?\n', '', json_str)
                json_str = re.sub(r'\n```$', '', json_str)
            
            events = json.loads(json_str)
            
            # Validate and filter events
            valid_events = []
            for event in events:
                if self._validate_event(event):
                    valid_events.append(event)
            
            logger.info(f"Extracted {len(valid_events)} events from message")
            return valid_events
            
        except Exception as e:
            logger.error(f"Error extracting events: {e}")
            return []
    
    def _validate_event(self, event: Dict) -> bool:
        """Validate extracted event data"""
        required_fields = ['title', 'event_type', 'event_date']
        
        # Check required fields
        if not all(field in event for field in required_fields):
            return False
        
        # Validate event_type
        valid_types = ['schedule', 'deadline', 'exam', 'meeting']
        if event['event_type'] not in valid_types:
            return False
        
        # Validate date format
        try:
            datetime.strptime(event['event_date'], '%Y-%m-%d')
        except:
            return False
        
        # Validate time format if present
        if event.get('event_time'):
            try:
                datetime.strptime(event['event_time'], '%H:%M')
            except:
                event['event_time'] = None
        
        # Check confidence threshold
        if event.get('confidence', 0) < 0.5:
            return False
        
        return True
    
    async def process_group_messages(
        self, 
        db: Session, 
        group_id: int,
        limit: int = 50
    ) -> List[ZaloEvent]:
        """
        Process recent messages in a group and extract events
        Returns list of newly created events
        """
        
        # Get group
        group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
        if not group:
            logger.error(f"Group {group_id} not found")
            return []
        
        # Get recent messages that haven't been processed
        messages = db.query(ZaloMessage).filter(
            ZaloMessage.group_id == group_id,
            ZaloMessage.extracted_events == None  # Not processed yet
        ).order_by(ZaloMessage.created_at.desc()).limit(limit).all()
        
        if not messages:
            logger.info(f"No unprocessed messages in group {group_id}")
            return []
        
        logger.info(f"Processing {len(messages)} messages for group {group_id}")
        
        created_events = []
        
        # Process each message
        for msg in messages:
            try:
                # Get context (previous messages)
                context_msgs = db.query(ZaloMessage).filter(
                    ZaloMessage.group_id == group_id,
                    ZaloMessage.created_at < msg.created_at
                ).order_by(ZaloMessage.created_at.desc()).limit(5).all()
                
                context = [m.content for m in reversed(context_msgs)]
                
                # Extract events
                events = await self.extract_events_from_message(
                    msg.content,
                    context
                )
                
                # Save extracted events info to message
                msg.extracted_events = events if events else []
                
                # Create ZaloEvent records
                for event_data in events:
                    # Check if similar event already exists
                    existing = db.query(ZaloEvent).filter(
                        ZaloEvent.group_id == group_id,
                        ZaloEvent.title == event_data['title'],
                        ZaloEvent.event_date == datetime.strptime(event_data['event_date'], '%Y-%m-%d').date()
                    ).first()
                    
                    if existing:
                        logger.info(f"Event already exists: {event_data['title']}")
                        continue
                    
                    # Create new event
                    new_event = ZaloEvent(
                        group_id=group_id,
                        title=event_data['title'],
                        event_type=event_data['event_type'],
                        event_date=datetime.strptime(event_data['event_date'], '%Y-%m-%d').date(),
                        event_time=event_data.get('event_time'),
                        description=event_data.get('description', ''),
                        remind_before_minutes=60,  # Default 1 hour
                        recurrence='once'
                    )
                    
                    db.add(new_event)
                    created_events.append(new_event)
                    logger.info(f"Created event: {new_event.title} on {new_event.event_date}")
                
                db.commit()
                
            except Exception as e:
                logger.error(f"Error processing message {msg.id}: {e}")
                db.rollback()
                continue
        
        logger.info(f"Created {len(created_events)} new events from messages")
        return created_events
    
    async def scan_all_groups(self, db: Session) -> Dict[int, List[ZaloEvent]]:
        """
        Scan all active groups for new events
        Returns dict of group_id -> list of created events
        """
        groups = db.query(ZaloGroup).filter(ZaloGroup.is_active == True).all()
        
        results = {}
        for group in groups:
            try:
                events = await self.process_group_messages(db, group.id)
                if events:
                    results[group.id] = events
            except Exception as e:
                logger.error(f"Error scanning group {group.id}: {e}")
                continue
        
        return results


# Global instance
event_extractor = EventExtractor()
