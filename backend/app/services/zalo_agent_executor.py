import logging
import json
from typing import Dict, List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session

from app.services.intent_parser import intent_parser
from app.services.zalo_group_service import zalo_group_service
from app.services.openrouter_ai import openrouter_service
from app.models.zalo_agent import ZaloGroup, ZaloEvent, ZaloReminder, ZaloAgentSession
from app.models.lecturer import Lecturer
from app.models.academic import ClassAdmin, CourseSection, Course
from app.models.student import Student
from app.models.user import User

logger = logging.getLogger(__name__)


class ZaloAgentExecutor:
    """
    Tool-based executor for Zalo AI Agent
    Handles action execution based on parsed intent
    """
    
    def __init__(self):
        pass
    
    async def execute(
        self,
        db: Session,
        lecturer_id: int,
        message: str,
        session_data: Optional[Dict] = None
    ) -> Dict:
        """
        Execute the appropriate tool based on intent
        
        Args:
            db: Database session
            lecturer_id: Lecturer ID
            message: User message
            session_data: Optional session context
        
        Returns:
            Dict with execution result
        """
        # Parse intent
        parsed = intent_parser.full_parse(message)
        intent = parsed["intent"]
        entities = parsed.get("entities", {})
        
        logger.info(f"ZaloAgent: Intent={intent}, Entities={entities}")
        
        # Get or create session
        session = self._get_or_create_session(db, lecturer_id, session_data)
        
        # Auto-select group if session has none
        if session and not session.group_id:
            latest_group = db.query(ZaloGroup).filter(
                ZaloGroup.lecturer_id == lecturer_id,
                ZaloGroup.is_active == True
            ).order_by(ZaloGroup.id.desc()).first()
            if latest_group:
                session.group_id = latest_group.id
                db.commit()
                logger.info(f"Auto-selected group: {latest_group.name} (ID: {latest_group.id})")
        
        # Execute based on intent
        if intent == "create_group":
            result = await self._create_zalo_group(db, lecturer_id, parsed, entities)
        elif intent == "add_student":
            result = await self._handle_add_student(db, lecturer_id, parsed, entities)
        elif intent == "schedule_event" or intent == "create_deadline":
            result = await self._execute_schedule_or_deadline(db, lecturer_id, parsed, entities, session)
        elif intent == "send_reminder":
            result = await self._send_reminder(db, parsed, entities, session)
        elif intent == "query_schedule" or intent == "query_events":
            result = await self._list_events(db, lecturer_id, parsed)
        else:
            result = {
                "success": False,
                "message": (
                    "Chưa hiểu yêu cầu. Các lệnh hỗ trợ:\n"
                    "• **Tạo nhóm**: \"Tạo nhóm Zalo cho môn X lớp Y\"\n"
                    "• **Đặt lịch**: \"Đặt lịch họp ngày 25/3 lúc 15h\"\n"
                    "• **Deadline**: \"Deadline nộp bài ngày 30/3\"\n"
                    "• **Nhắc nhở**: \"Gửi nhắc nhở cho nhóm\"\n"
                    "• **Xem sự kiện**: \"Xem lịch sắp tới\""
                ),
                "intent": intent,
            }
        
        # Update session
        if session:
            session.last_message_at = datetime.utcnow()
            session.memory_context = session_data or {}
            db.commit()
        
        return result
    
    def _get_or_create_session(
        self,
        db: Session,
        lecturer_id: int,
        session_data: Optional[Dict]
    ) -> Optional[ZaloAgentSession]:
        """Get or create agent session"""
        group_id = session_data.get("group_id") if session_data else None
        
        if group_id:
            session = db.query(ZaloAgentSession).filter(
                ZaloAgentSession.lecturer_id == lecturer_id,
                ZaloAgentSession.group_id == group_id,
                ZaloAgentSession.status == "active"
            ).first()
            
            if session:
                return session
        
        # Create new session
        session = ZaloAgentSession(
            lecturer_id=lecturer_id,
            group_id=group_id,
            session_type="chat",
            status="active",
            memory_context={}
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        return session
    
    async def _create_zalo_group(
        self,
        db: Session,
        lecturer_id: int,
        parsed: Dict,
        entities: Dict
    ) -> Dict:
        """Create a Zalo group for a class"""
        try:
            from app.models.user import User
            
            create_data = parsed.get("create_group_data", {})
            
            course_name = create_data.get("course_name")
            class_code = create_data.get("class_code")
            course_code = create_data.get("course_code")
            
            if not course_name or not class_code:
                return {
                    "success": False,
                    "message": "Vui lòng cung cấp đầy đủ thông tin: tên môn học và lớp."
                }
            
            # Find class admin
            class_admin = db.query(ClassAdmin).filter(
                ClassAdmin.code.ilike(f"%{class_code}%")
            ).first()
            
            if not class_admin:
                return {
                    "success": False,
                    "message": f"Không tìm thấy lớp {class_code} trong hệ thống."
                }
            
            # Get list of students BEFORE creating group
            students = db.query(Student).filter(
                Student.class_admin_id == class_admin.id,
                Student.enrollment_status == "active"
            ).all()
            
            # Build student list with phone numbers (ONLY real phones, not default)
            student_list = []
            for student in students:
                if student.user:
                    user = db.query(User).filter(User.id == student.user_id).first()
                    if user:
                        # Only include if phone is not default value
                        if user.zalo_phone and user.zalo_phone != "0123456789":
                            student_list.append({
                                "student_code": student.student_code,
                                "full_name": user.full_name,
                                "zalo_phone": user.zalo_phone
                            })
            
            # Count students without real phone
            total_students = len(students)
            students_with_phone = len(student_list)
            students_without_phone = total_students - students_with_phone
            
            # Create group with all students
            result = zalo_group_service.create_group_with_students(
                db=db,
                lecturer_id=lecturer_id,
                course_name=course_name,
                class_code=class_code,
                class_admin_id=class_admin.id,
                course_code=course_code
            )
            
            return {
                "success": True,
                "message": f"✅ Đã tạo nhóm Zalo '{result['group'].name}' với {result['total_students']} sinh viên!",
                "data": {
                    "group_id": result["group"].id,
                    "zalo_group_id": result["group"].zalo_group_id,
                    "group_name": result["group"].name,
                    "member_count": result["total_students"],
                    "students": student_list,  # Only students with real phone numbers
                    "students_with_phone": students_with_phone,
                    "students_without_phone": students_without_phone
                }
            }
            
        except Exception as e:
            logger.error(f"Error creating Zalo group: {e}")
            return {
                "success": False,
                "message": f"Lỗi khi tạo nhóm: {str(e)[:100]}"
            }
    
    async def _add_students_to_group(
        self,
        db: Session,
        group_id: int,
        student_ids: List[int]
    ) -> Dict:
        """Add students to an existing group"""
        try:
            members = zalo_group_service.add_students_to_group(db, group_id, student_ids)
            
            return {
                "success": True,
                "message": f"✅ Đã thêm {len(members)} sinh viên vào nhóm.",
                "data": {"added_count": len(members)}
            }
        except Exception as e:
            logger.error(f"Error adding students: {e}")
            return {
                "success": False,
                "message": f"Lỗi: {str(e)[:100]}"
            }
    
    async def _handle_add_student(
        self,
        db: Session,
        lecturer_id: int,
        parsed: Dict,
        entities: Dict
    ) -> Dict:
        """Handle add_student intent - add students to a Zalo group"""
        try:
            class_code = entities.get("class_code")
            
            # Find the target group - by class_code or latest
            if class_code:
                group = db.query(ZaloGroup).filter(
                    ZaloGroup.lecturer_id == lecturer_id,
                    ZaloGroup.class_code == class_code,
                    ZaloGroup.is_active == True
                ).first()
            else:
                group = db.query(ZaloGroup).filter(
                    ZaloGroup.lecturer_id == lecturer_id,
                    ZaloGroup.is_active == True
                ).order_by(ZaloGroup.id.desc()).first()
            
            if not group:
                return {
                    "success": False,
                    "message": "Chưa tìm thấy nhóm Zalo phù hợp. Hãy tạo nhóm trước."
                }
            
            # Use the existing add_students_to_group
            result = await zalo_group_service.add_students_to_group(
                db=db,
                group_id=group.id
            )
            
            return {
                "success": True,
                "message": f"✅ Đã thêm sinh viên vào nhóm **{group.name}**.",
                "data": {
                    "group_id": group.id,
                    "group_name": group.name,
                }
            }
        except Exception as e:
            logger.error(f"Error adding students: {e}")
            return {
                "success": False,
                "message": f"Lỗi khi thêm sinh viên: {str(e)[:100]}"
            }
    
    async def _send_group_message(
        self,
        db: Session,
        group_id: int,
        message: str
    ) -> Dict:
        """Send message to Zalo group"""
        # In real implementation, this would use Zalo API
        # For now, just store in DB
        zalo_msg = zalo_group_service.store_message(
            db=db,
            group_id=group_id,
            sender_zalo_id="lecturer",
            sender_name="Giảng viên",
            content=message
        )
        
        return {
            "success": True,
            "message": f"Đã gửi tin nhắn đến nhóm.",
            "data": {"message_id": zalo_msg.id}
        }
    
    async def _execute_schedule_or_deadline(
        self,
        db: Session,
        lecturer_id: int,
        parsed: Dict,
        entities: Dict,
        session: ZaloAgentSession
    ) -> Dict:
        """Create event or deadline"""
        try:
            # Get current group from session or auto-select
            group_id = session.group_id if session else None
            
            if not group_id:
                # Try to auto-select latest group for this lecturer
                latest_group = db.query(ZaloGroup).filter(
                    ZaloGroup.lecturer_id == lecturer_id,
                    ZaloGroup.is_active == True
                ).order_by(ZaloGroup.id.desc()).first()
                if latest_group:
                    group_id = latest_group.id
                    logger.info(f"Auto-selected group for event: {latest_group.name}")
                else:
                    return {
                        "success": False,
                        "message": "Bạn chưa có nhóm Zalo nào. Hãy tạo nhóm trước bằng lệnh: \"Tạo nhóm Zalo cho môn X lớp Y\""
                    }
            
            group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
            if not group:
                return {
                    "success": False,
                    "message": "Nhóm không tồn tại."
                }
            
            # Parse event/deadline data
            if parsed["intent"] == "create_deadline":
                data = parsed.get("deadline_data", {})
                event_type = "deadline"
            else:
                data = parsed.get("event_data", {})
                event_type = "schedule"
            
            event_date = data.get("date") or entities.get("date") or entities.get("relative_date")
            
            if not event_date:
                return {
                    "success": False,
                    "message": "Vui lòng cung cấp ngày diễn ra sự kiện/deadline."
                }
            
            # Create event
            event = ZaloEvent(
                group_id=group_id,
                title=data.get("title", "Sự kiện mới"),
                event_type=event_type,
                event_date=event_date,
                event_time=data.get("time") or data.get("due_time"),
                description=data.get("description")
            )
            db.add(event)
            db.commit()
            db.refresh(event)
            
            # Create reminder (1 day before)
            from datetime import timedelta
            reminder_time = datetime.combine(event_date, datetime.min.time()) - timedelta(days=1)
            
            reminder = ZaloReminder(
                group_id=group_id,
                event_id=event.id,
                title=event.title,
                remind_at=reminder_time,
                message=f"⏰ Nhắc nhở: {event.title} diễn ra vào ngày mai!"
            )
            db.add(reminder)
            db.commit()
            
            return {
                "success": True,
                "message": f"✅ Đã tạo {event_type}: '{event.title}' vào ngày {event_date}. Sẽ nhắc trước 1 ngày!",
                "data": {
                    "event_id": event.id,
                    "event_date": str(event_date),
                    "reminder_set": True
                }
            }
            
        except Exception as e:
            logger.error(f"Error creating event/deadline: {e}")
            return {
                "success": False,
                "message": f"Lỗi: {str(e)[:100]}"
            }
    
    async def _send_reminder(
        self,
        db: Session,
        parsed: Dict,
        entities: Dict,
        session: ZaloAgentSession
    ) -> Dict:
        """Send reminder to group"""
        try:
            group_id = session.group_id if session else None
            
            if not group_id:
                # Auto-select latest group
                latest_group = db.query(ZaloGroup).filter(
                    ZaloGroup.is_active == True
                ).order_by(ZaloGroup.id.desc()).first()
                if latest_group:
                    group_id = latest_group.id
                else:
                    return {
                        "success": False,
                        "message": "Chưa có nhóm Zalo nào. Hãy tạo nhóm trước."
                    }
            
            # Get upcoming events
            from datetime import date
            events = db.query(ZaloEvent).filter(
                ZaloEvent.group_id == group_id,
                ZaloEvent.event_date >= date.today()
            ).order_by(ZaloEvent.event_date).limit(5).all()
            
            if not events:
                return {
                    "success": True,
                    "message": "Không có sự kiện nào sắp tới."
                }
            
            # Build reminder message
            message = "📅 Lịch sắp tới:\n\n"
            for e in events:
                date_str = e.event_date.strftime("%d/%m/%Y")
                time_str = f" - {e.event_time}" if e.event_time else ""
                message += f"• {e.title}: {date_str}{time_str}\n"
            
            # Store message
            zalo_group_service.store_message(
                db=db,
                group_id=group_id,
                sender_zalo_id="system",
                sender_name="AI Agent",
                content=message
            )
            
            return {
                "success": True,
                "message": "Đã gửi lịch remind đến nhóm.",
                "data": {"event_count": len(events)}
            }
            
        except Exception as e:
            logger.error(f"Error sending reminder: {e}")
            return {
                "success": False,
                "message": f"Lỗi: {str(e)[:100]}"
            }
    
    async def _get_group_info(
        self,
        db: Session,
        group_id: int
    ) -> Dict:
        """Get group information"""
        group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
        
        if not group:
            return {
                "success": False,
                "message": "Không tìm thấy nhóm."
            }
        
        members = zalo_group_service.get_group_members(db, group_id)
        
        return {
            "success": True,
            "data": {
                "group_id": group.id,
                "name": group.name,
                "course_code": group.course_code,
                "class_code": group.class_code,
                "member_count": len(members),
                "description": group.description
            }
        }
    
    async def _list_events(
        self,
        db: Session,
        lecturer_id: int,
        parsed: Dict
    ) -> Dict:
        """List events for lecturer's groups"""
        try:
            groups = zalo_group_service.get_groups_by_lecturer(db, lecturer_id)
            
            if not groups:
                return {
                    "success": True,
                    "message": "Bạn chưa có nhóm Zalo nào.",
                    "data": {"events": []}
                }
            
            from datetime import date
            all_events = []
            
            for group in groups:
                events = db.query(ZaloEvent).filter(
                    ZaloEvent.group_id == group.id,
                    ZaloEvent.event_date >= date.today()
                ).order_by(ZaloEvent.event_date).all()
                
                for e in events:
                    all_events.append({
                        "group_name": group.name,
                        "title": e.title,
                        "type": e.event_type,
                        "date": str(e.event_date),
                        "time": e.event_time,
                        "description": e.description
                    })
            
            if not all_events:
                return {
                    "success": True,
                    "message": "Không có sự kiện nào sắp tới.",
                    "data": {"events": []}
                }
            
            return {
                "success": True,
                "message": f"Có {len(all_events)} sự kiện sắp tới.",
                "data": {"events": all_events}
            }
            
        except Exception as e:
            logger.error(f"Error listing events: {e}")
            return {
                "success": False,
                "message": f"Lỗi: {str(e)[:100]}"
            }
    
    async def _extract_schedule_from_message(
        self,
        db: Session,
        group_id: int,
        message_content: str
    ) -> Dict:
        """
        Use AI to extract schedule, events, deadlines from message
        """
        prompt = f"""Phân tích tin nhắn sau và trích xuất thông tin lịch học, deadline, sự kiện.

Tin nhắn: {message_content}

Trả lời JSON:
{{
    "events": [{{"title": "...", "date": "YYYY-MM-DD", "time": "HH:MM", "type": "schedule/deadline"}}],
    "deadlines": [{{"title": "...", "due_date": "YYYY-MM-DD", "due_time": "HH:MM"}}],
    "schedule": [{{"day_of_week": 0-6, "time": "HH:MM-HH:MM", "description": "..."}}]
}}

Nếu không có thông tin, trả về JSON rỗng."""
        
        try:
            response = await openrouter_service.generate_content(prompt)
            
            # Try to parse JSON from response
            import re
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                extracted = json.loads(json_match.group())
                
                # Store extracted data
                zalo_group_service.store_message(
                    db=db,
                    group_id=group_id,
                    sender_zalo_id="ai_extractor",
                    sender_name="AI Extractor",
                    content=message_content,
                    extracted_data=extracted
                )
                
                # Create events from extracted data
                if extracted.get("events"):
                    for evt in extracted["events"]:
                        event = ZaloEvent(
                            group_id=group_id,
                            title=evt.get("title"),
                            event_type=evt.get("type", "schedule"),
                            event_date=datetime.strptime(evt["date"], "%Y-%m-%d").date(),
                            event_time=evt.get("time")
                        )
                        db.add(event)
                    db.commit()
                
                return {
                    "success": True,
                    "message": f"Đã trích xuất {len(extracted.get('events', []))} sự kiện từ tin nhắn.",
                    "data": extracted
                }
            
            return {
                "success": False,
                "message": "Không thể trích xuất thông tin từ tin nhắn."
            }
            
        except Exception as e:
            logger.error(f"Error extracting schedule: {e}")
            return {
                "success": False,
                "message": f"Lỗi: {str(e)[:100]}"
            }
    
    async def _query_class_students(
        self,
        db: Session,
        class_code: str
    ) -> Dict:
        """Query students in a class"""
        class_admin = db.query(ClassAdmin).filter(
            ClassAdmin.code.ilike(f"%{class_code}%")
        ).first()
        
        if not class_admin:
            return {
                "success": False,
                "message": f"Không tìm thấy lớp {class_code}."
            }
        
        students = db.query(Student).filter(
            Student.class_admin_id == class_admin.id,
            Student.enrollment_status == "active"
        ).all()
        
        student_list = [
            {
                "id": s.id,
                "code": s.student_code,
                "name": s.user.full_name if s.user else "N/A"
            }
            for s in students
        ]
        
        return {
            "success": True,
            "data": {
                "class_code": class_admin.code,
                "student_count": len(student_list),
                "students": student_list
            }
        }


zalo_agent_executor = ZaloAgentExecutor()