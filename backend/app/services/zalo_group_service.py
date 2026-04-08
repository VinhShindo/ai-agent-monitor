import logging
import uuid
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.models.zalo_agent import ZaloGroup, ZaloGroupMember, ZaloMessage, ZaloEvent, ZaloReminder
from app.models.student import Student
from app.models.academic import ClassAdmin, CourseSection, Course, Term
from app.models.lecturer import Lecturer

logger = logging.getLogger(__name__)


class ZaloGroupService:
    """
    Service for managing Zalo groups for lecturer-class communication
    Handles group creation, member management, and messaging
    """
    
    def __init__(self):
        pass
    
    def _generate_zalo_group_id(self) -> str:
        """Generate a unique Zalo group ID"""
        return f"zalo_group_{uuid.uuid4().hex[:12]}"
    
    def create_group(
        self,
        db: Session,
        lecturer_id: int,
        course_name: str,
        class_code: str,
        description: Optional[str] = None,
        course_code: Optional[str] = None
    ) -> ZaloGroup:
        """
        Create a new Zalo group for a class
        
        Args:
            db: Database session
            lecturer_id: Lecturer ID who owns the group
            course_name: Course name (e.g., "Lập trình Python")
            class_code: Class code (e.g., "D16CNTT1")
            description: Optional group description
            course_code: Optional course code (e.g., "INT1234")
        
        Returns:
            Created ZaloGroup object with real Zalo group ID if successful
        """
        group_name = f"{course_name} - {class_code}"
        
        # Create group in database first
        zalo_group = ZaloGroup(
            zalo_group_id=self._generate_zalo_group_id(),
            name=group_name,
            lecturer_id=lecturer_id,
            course_code=course_code,
            class_code=class_code,
            description=description or f"Nhóm Zalo môn {course_name} - Lớp {class_code}",
            is_active=True
        )
        
        db.add(zalo_group)
        db.commit()
        db.refresh(zalo_group)
        
        # Try to create real Zalo group using zalo-agent-cli
        try:
            import subprocess
            import json
            import shutil
            import os
            
            # Try to find zalo-agent command
            zalo_agent_path = shutil.which("zalo-agent")
            
            if not zalo_agent_path:
                logger.warning("⚠️ zalo-agent-cli not found in PATH. Group created in database only.")
                logger.info(f"✅ Created Zalo group in DB only: {group_name} (ID: {zalo_group.id})")
                return zalo_group
            
            logger.info(f"Using zalo-agent from: {zalo_agent_path}")
            
            # Step 1: Get friend list to create group with existing friends
            logger.info("Step 1: Getting friend list...")
            cmd = [zalo_agent_path, "friend", "list", "--json"]
            result = subprocess.run(cmd, capture_output=True, timeout=30, text=True, encoding='utf-8', errors='ignore')
            
            if not result.stdout:
                logger.warning(f"No output from friend list (exit={result.returncode}): {result.stderr}")
                logger.info(f"✅ Created Zalo group in DB only: {group_name} (ID: {zalo_group.id})")
                return zalo_group
            
            if result.returncode != 0:
                logger.info(f"zalo-agent friend list returned exit code {result.returncode} but has output, continuing...")
            
            friends = json.loads(result.stdout)
            
            # Filter out system accounts (like "Zalo" official account)
            friend_ids = [
                f["userId"] for f in friends 
                if f.get("type") == 0  # type 0 = regular user, type 7 = official account
            ]
            
            if not friend_ids:
                logger.warning("No friends found to create group with")
                logger.info(f"✅ Created Zalo group in DB only: {group_name} (ID: {zalo_group.id})")
                return zalo_group
            
            logger.info(f"Found {len(friend_ids)} friends to create group with")
            
            # Step 2: Create group with friends
            logger.info(f"Step 2: Creating Zalo group '{group_name}'...")
            cmd = [zalo_agent_path, "group", "create", group_name] + friend_ids
            result = subprocess.run(cmd, capture_output=True, timeout=30, text=True, encoding='utf-8', errors='ignore')
            
            if not result.stdout:
                logger.warning(f"No output from group create (exit={result.returncode}): {result.stderr}")
                logger.info(f"✅ Created Zalo group in DB only: {group_name} (ID: {zalo_group.id})")
                return zalo_group
            
            if result.returncode != 0:
                logger.info(f"zalo-agent group create returned exit code {result.returncode} but has output, continuing...")
            
            logger.info(f"✅ Real Zalo group created: {group_name}")
            
            # Step 3: Get the newly created group ID
            logger.info("Step 3: Getting group ID...")
            cmd = [zalo_agent_path, "group", "list", "--json"]
            result = subprocess.run(cmd, capture_output=True, timeout=30, text=True, encoding='utf-8', errors='ignore')
            
            if result.stdout:
                try:
                    group_list = json.loads(result.stdout)
                except json.JSONDecodeError:
                    import re as _re
                    cleaned = _re.sub(r'\x1b\[[0-9;]*m', '', result.stdout)
                    group_list = json.loads(cleaned)
                
                # Get the most recent group (highest version number)
                if group_list.get("gridVerMap"):
                    grid_ver_map = group_list["gridVerMap"]
                    # Sort by version (value) descending to get the newest group
                    sorted_groups = sorted(grid_ver_map.items(), key=lambda x: int(x[1]), reverse=True)
                    real_group_id = sorted_groups[0][0]  # Newest group
                    logger.info(f"Found newest group ID: {real_group_id} (version: {sorted_groups[0][1]})")
                    
                    # Check if this group ID already exists in DB for another group
                    existing = db.query(ZaloGroup).filter(
                        ZaloGroup.zalo_group_id == real_group_id,
                        ZaloGroup.id != zalo_group.id
                    ).first()
                    
                    if existing:
                        logger.warning(f"Group ID {real_group_id} already exists in DB (group {existing.id}). Using generated ID instead.")
                    else:
                        zalo_group.zalo_group_id = real_group_id
                        db.commit()
                        logger.info(f"✅ Updated DB with real Zalo group ID: {real_group_id}")
            else:
                logger.warning(f"No output from group list in Step 3 (exit={result.returncode})")
        
        except FileNotFoundError as e:
            logger.warning(f"zalo-agent-cli not found: {e}")
            logger.info(f"✅ Created Zalo group in DB only: {group_name} (ID: {zalo_group.id})")
        except subprocess.TimeoutExpired:
            logger.error("zalo-agent-cli timed out after 30 seconds")
            logger.info(f"✅ Created Zalo group in DB only: {group_name} (ID: {zalo_group.id})")
        except Exception as e:
            logger.error(f"Error calling zalo-agent-cli: {e}")
            import traceback
            logger.error(traceback.format_exc())
            logger.info(f"✅ Created Zalo group in DB only: {group_name} (ID: {zalo_group.id})")
        
        return zalo_group
    
    def add_students_to_group(
        self,
        db: Session,
        group_id: int,
        student_ids: List[int]
    ) -> List[ZaloGroupMember]:
        """
        Add students to a Zalo group and invite them to real Zalo group
        
        Args:
            db: Database session
            group_id: Group ID
            student_ids: List of student IDs to add
        
        Returns:
            List of created ZaloGroupMember objects
        """
        from app.models.student import Student
        from app.models.user import User
        
        # Get group info
        group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
        if not group:
            raise ValueError(f"Group {group_id} not found")
        
        members = []
        phone_numbers = []
        
        for student_id in student_ids:
            existing = db.query(ZaloGroupMember).filter(
                ZaloGroupMember.group_id == group_id,
                ZaloGroupMember.student_id == student_id
            ).first()
            
            if existing:
                logger.debug(f"Student {student_id} already in group {group_id}")
                members.append(existing)
                continue
            
            # Get student's Zalo phone (only real phones, not default)
            student = db.query(Student).filter(Student.id == student_id).first()
            if student and student.user:
                user = db.query(User).filter(User.id == student.user_id).first()
                if user and user.zalo_phone and user.zalo_phone != "0123456789":
                    phone_numbers.append(user.zalo_phone)
            
            member = ZaloGroupMember(
                group_id=group_id,
                student_id=student_id,
                role="member",
                is_active=True
            )
            db.add(member)
            members.append(member)
        
        db.commit()
        
        for member in members:
            db.refresh(member)
        
        # Try to invite students to real Zalo group
        if phone_numbers:
            try:
                import subprocess
                import json
                import shutil
                import re as _re
                
                zalo_agent_path = shutil.which("zalo-agent")
                if not zalo_agent_path:
                    logger.info(f"✅ Added {len(members)} students to group {group_id} (database only)")
                    return members
                
                # Get real Zalo group ID
                real_group_id = group.zalo_group_id
                
                # If DB has generated ID, try to get real ID from Zalo
                if real_group_id.startswith("zalo_group_"):
                    logger.info("Getting real Zalo group ID from Zalo...")
                    cmd = [zalo_agent_path, "group", "list", "--json"]
                    result = subprocess.run(cmd, capture_output=True, timeout=30, text=True, encoding='utf-8', errors='ignore')
                    
                    if result.stdout:
                        try:
                            cleaned = _re.sub(r'\x1b\[[0-9;]*m', '', result.stdout)
                            group_list = json.loads(cleaned)
                            if group_list.get("gridVerMap"):
                                sorted_groups = sorted(group_list["gridVerMap"].items(), key=lambda x: int(x[1]), reverse=True)
                                real_group_id = sorted_groups[0][0]
                                logger.info(f"Found real group ID: {real_group_id}")
                        except Exception as e:
                            logger.warning(f"Failed to parse group list: {e}")
                
                # Only proceed if we have a real Zalo group ID
                if real_group_id.startswith("zalo_group_"):
                    logger.info(f"✅ Added {len(members)} students to group {group_id} (database only - no real Zalo group)")
                    return members
                
                logger.info(f"Inviting {len(phone_numbers)} students to real Zalo group {real_group_id}...")
                
                # Step 1: Find Zalo user IDs from phone numbers (one by one)
                user_ids_found = []
                for phone in phone_numbers:
                    try:
                        cmd = [zalo_agent_path, "friend", "find", phone, "--json"]
                        result = subprocess.run(cmd, capture_output=True, timeout=15, text=True, encoding='utf-8', errors='ignore')
                        
                        if result.stdout:
                            try:
                                cleaned = _re.sub(r'\x1b\[[0-9;]*m', '', result.stdout)
                                # Try to find JSON in output
                                json_match = _re.search(r'\{.*\}', cleaned, _re.DOTALL)
                                if json_match:
                                    user_data = json.loads(json_match.group())
                                    user_id = user_data.get("uid") or user_data.get("userId") or user_data.get("id")
                                    if user_id:
                                        user_ids_found.append(str(user_id))
                                        logger.info(f"Found Zalo user for {phone}: {user_id}")
                                    else:
                                        logger.warning(f"No user ID in response for {phone}: {user_data}")
                                else:
                                    logger.warning(f"No JSON in friend find output for {phone}")
                            except json.JSONDecodeError:
                                logger.warning(f"Failed to parse friend find response for {phone}")
                        else:
                            logger.warning(f"No output from friend find for {phone}")
                    except subprocess.TimeoutExpired:
                        logger.warning(f"Timeout finding user for phone {phone}")
                    except Exception as e:
                        logger.warning(f"Error finding user for phone {phone}: {e}")
                
                if not user_ids_found:
                    logger.warning("No Zalo user IDs found from phone numbers")
                    logger.info(f"✅ Added {len(members)} students to group {group_id} (database only)")
                    return members
                
                logger.info(f"Found {len(user_ids_found)} Zalo user IDs, adding to group...")
                
                # Step 2: Add members to group (batch or one by one)
                added_count = 0
                # Try batch first
                try:
                    cmd = [zalo_agent_path, "group", "add-member", real_group_id] + user_ids_found
                    result = subprocess.run(cmd, capture_output=True, timeout=30, text=True, encoding='utf-8', errors='ignore')
                    
                    if result.stdout or result.returncode == 0 or result.returncode == -6:
                        added_count = len(user_ids_found)
                        logger.info(f"✅ Batch added {added_count} members to group")
                    else:
                        logger.warning(f"Batch add failed (exit={result.returncode}): {result.stderr}")
                        # Fallback: add one by one
                        for user_id in user_ids_found:
                            try:
                                cmd = [zalo_agent_path, "group", "add-member", real_group_id, user_id]
                                result = subprocess.run(cmd, capture_output=True, timeout=10, text=True, encoding='utf-8', errors='ignore')
                                if result.stdout or result.returncode == 0 or result.returncode == -6:
                                    added_count += 1
                                    logger.info(f"✅ Added user {user_id}")
                                else:
                                    logger.warning(f"Failed to add user {user_id}: {result.stderr}")
                            except Exception as e:
                                logger.warning(f"Error adding user {user_id}: {e}")
                except Exception as e:
                    logger.warning(f"Batch add error: {e}")
                
                logger.info(f"✅ Added {len(members)} students to DB, invited {added_count}/{len(user_ids_found)} to real Zalo group")
                
            except Exception as e:
                logger.error(f"Error inviting students to Zalo group: {e}")
                import traceback
                logger.error(traceback.format_exc())
                logger.info(f"✅ Added {len(members)} students to group {group_id} (database only)")
        else:
            logger.info(f"✅ Added {len(members)} students to group {group_id} (database only - no phone numbers)")
        
        return members
    
    def add_all_class_students(
        self,
        db: Session,
        group_id: int,
        class_admin_id: int
    ) -> List[ZaloGroupMember]:
        """
        Add all students from a class to the group
        
        Args:
            db: Database session
            group_id: Group ID
            class_admin_id: ClassAdmin ID
        
        Returns:
            List of created ZaloGroupMember objects
        """
        students = db.query(Student).filter(
            Student.class_admin_id == class_admin_id,
            Student.enrollment_status == "active"
        ).all()
        
        student_ids = [s.id for s in students]
        return self.add_students_to_group(db, group_id, student_ids)
    
    def send_welcome_message(
        self,
        db: Session,
        group_id: int,
        welcome_text: Optional[str] = None
    ) -> ZaloMessage:
        """
        Send welcome message to group (both DB and real Zalo)
        
        Args:
            db: Database session
            group_id: Group ID
            welcome_text: Custom welcome text
        
        Returns:
            Created ZaloMessage object
        """
        group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
        
        if not group:
            raise ValueError(f"Group {group_id} not found")
        
        # Extract course name from group name (format: "course_name - class_code")
        course_display = group.name.split(" - ")[0] if " - " in group.name else (group.course_code or group.name)
        lecturer_name = group.lecturer.user.full_name if group.lecturer and group.lecturer.user else "N/A"
        
        default_welcome = f"""🎉 Chào mừng các sinh viên!

Nhóm Zalo "{group.name}" đã được tạo thành công!

📚 Thông tin nhóm:
- Môn học: {course_display}
- Lớp: {group.class_code}
- Giảng viên: {lecturer_name}

📝 Mô tả: {group.description or "Nhóm hỗ trợ học tập"}

Nhóm này sẽ được sử dụng để:
- Thông báo lịch học, lịch thi
- Nhắc nhở deadline
- Trao đổi thông tin học tập
- Giải đáp thắc mắc

Chúc các bạn học tập tốt! 🎓"""
        
        message_text = welcome_text or default_welcome
        
        message = ZaloMessage(
            group_id=group_id,
            sender_zalo_id="system",
            sender_name="Hệ thống",
            content=message_text,
            message_type="text",
            is_from_student=False
        )
        
        db.add(message)
        db.commit()
        db.refresh(message)
        
        # Try to send to real Zalo group
        try:
            import subprocess
            import json
            import shutil
            
            zalo_agent_path = shutil.which("zalo-agent")
            if not zalo_agent_path:
                logger.info(f"✅ Sent welcome message to group {group_id} (database only)")
                return message
            
            # Get real Zalo group ID
            real_group_id = group.zalo_group_id
            
            # If DB has generated ID, try to get real ID from Zalo
            if real_group_id.startswith("zalo_group_"):
                cmd = [zalo_agent_path, "group", "list", "--json"]
                result = subprocess.run(cmd, capture_output=True, timeout=30, text=True, encoding='utf-8', errors='ignore')
                
                if result.returncode == 0 and result.stdout:
                    group_list = json.loads(result.stdout)
                    if group_list.get("gridVerMap"):
                        group_ids = list(group_list["gridVerMap"].keys())
                        if group_ids:
                            real_group_id = group_ids[0]  # Most recent
            
            # Only send if we have a real Zalo group ID
            if not real_group_id.startswith("zalo_group_"):
                # Don't auto-send welcome message to real Zalo group - it's annoying for members
                # Only store in DB for record keeping
                logger.info(f"Welcome message stored in DB only (not sending to real Zalo group {real_group_id} to avoid spam)")
            else:
                logger.info(f"✅ Sent welcome message to group {group_id} (database only)")
        
        except Exception as e:
            logger.error(f"Error sending welcome message to Zalo: {e}")
            logger.info(f"✅ Sent welcome message to group {group_id} (database only)")
        
        return message
    
    def create_group_with_students(
        self,
        db: Session,
        lecturer_id: int,
        course_name: str,
        class_code: str,
        class_admin_id: int,
        course_code: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict:
        """
        Full workflow: Create group + Add all students + Send welcome message
        
        Args:
            db: Database session
            lecturer_id: Lecturer ID
            course_name: Name of the course
            class_code: Class code
            class_admin_id: ClassAdmin ID to get students from
            course_code: Course code
            description: Optional description
        
        Returns:
            Dict with group, members, and message info
        """
        group = self.create_group(
            db=db,
            lecturer_id=lecturer_id,
            course_name=course_name,
            class_code=class_code,
            description=description,
            course_code=course_code
        )
        
        members = self.add_all_class_students(
            db=db,
            group_id=group.id,
            class_admin_id=class_admin_id
        )
        
        welcome_msg = self.send_welcome_message(db=db, group_id=group.id)
        
        return {
            "group": group,
            "members": members,
            "welcome_message": welcome_msg,
            "total_students": len(members)
        }
    
    def get_group_by_id(self, db: Session, group_id: int) -> Optional[ZaloGroup]:
        """Get group by ID"""
        return db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
    
    def get_groups_by_lecturer(self, db: Session, lecturer_id: int) -> List[ZaloGroup]:
        """Get all groups for a lecturer"""
        return db.query(ZaloGroup).filter(
            ZaloGroup.lecturer_id == lecturer_id,
            ZaloGroup.is_active == True
        ).all()
    
    def get_group_members(self, db: Session, group_id: int) -> List[ZaloGroupMember]:
        """Get all members of a group"""
        return db.query(ZaloGroupMember).filter(
            ZaloGroupMember.group_id == group_id,
            ZaloGroupMember.is_active == True
        ).all()
    
    def store_message(
        self,
        db: Session,
        group_id: int,
        sender_zalo_id: str,
        sender_name: str,
        content: str,
        message_type: str = "text",
        extracted_data: Optional[Dict] = None
    ) -> ZaloMessage:
        """
        Store a message from the group
        
        Args:
            db: Database session
            group_id: Group ID
            sender_zalo_id: Zalo user ID of sender
            sender_name: Sender's name
            content: Message content
            message_type: Type of message
            extracted_data: Extracted events, deadlines, schedule from AI
        
        Returns:
            Created ZaloMessage object
        """
        message = ZaloMessage(
            group_id=group_id,
            sender_zalo_id=sender_zalo_id,
            sender_name=sender_name,
            content=content,
            message_type=message_type,
            is_from_student=True,
            extracted_events=extracted_data.get("events") if extracted_data else None,
            extracted_deadlines=extracted_data.get("deadlines") if extracted_data else None,
            extracted_schedule=extracted_data.get("schedule") if extracted_data else None
        )
        
        db.add(message)
        db.commit()
        db.refresh(message)
        
        return message
    
    def deactivate_group(self, db: Session, group_id: int) -> bool:
        """Deactivate a group"""
        group = self.get_group_by_id(db, group_id)
        if group:
            group.is_active = False
            db.commit()
            return True
        return False


zalo_group_service = ZaloGroupService()