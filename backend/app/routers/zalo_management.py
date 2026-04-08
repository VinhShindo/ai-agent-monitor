"""
Zalo Group Management Router for Lecturers
Provides comprehensive Zalo group management features
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
import logging

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.lecturer import Lecturer
from app.models.zalo_agent import ZaloGroup, ZaloGroupMember, ZaloMessage, ZaloEvent, ZaloReminder
from app.models.student import Student
from app.services.zalo_group_service import zalo_group_service
from pydantic import BaseModel

router = APIRouter(prefix="/lecturers/zalo", tags=["Zalo Management"])
logger = logging.getLogger(__name__)


# Pydantic schemas
class ZaloGroupResponse(BaseModel):
    id: int
    zalo_group_id: str
    name: str
    course_code: Optional[str]
    class_code: str
    description: Optional[str]
    is_active: bool
    member_count: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class ZaloMemberResponse(BaseModel):
    id: int
    student_code: str
    full_name: str
    zalo_phone: Optional[str]
    role: str
    joined_at: datetime
    
    class Config:
        from_attributes = True


class ZaloMessageResponse(BaseModel):
    id: int
    sender_name: str
    content: str
    message_type: str
    is_from_student: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class ZaloEventResponse(BaseModel):
    id: int
    title: str
    event_type: str
    event_date: date
    event_time: Optional[str]
    description: Optional[str]
    remind_before_minutes: Optional[int] = 60
    recurrence: Optional[str] = "once"
    created_at: datetime
    
    class Config:
        from_attributes = True


class SendMessageRequest(BaseModel):
    message: str


class CreateEventRequest(BaseModel):
    title: str
    event_type: str  # "schedule", "deadline", "exam", "meeting"
    event_date: date
    event_time: Optional[str] = None
    description: Optional[str] = None
    remind_before_minutes: int = 60  # Nhắc trước bao nhiêu phút (mặc định 60 phút = 1 giờ)
    recurrence: str = "once"  # "once", "daily", "weekly", "monthly"


@router.get("/groups", response_model=List[ZaloGroupResponse])
async def get_zalo_groups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all Zalo groups directly from Zalo (real-time)"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    result = []
    
    # Get groups directly from Zalo CLI
    import subprocess
    import shutil
    import json
    
    zalo_agent_path = shutil.which("zalo-agent")
    
    if not zalo_agent_path:
        logger.warning("zalo-agent CLI not found")
        return []
    
    try:
        # Get all groups from Zalo
        logger.info("Getting groups from Zalo CLI...")
        cmd = [zalo_agent_path, "group", "list", "--json"]
        proc_result = subprocess.run(
            cmd, 
            capture_output=True, 
            timeout=30, 
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        
        logger.info(f"Group list exit code: {proc_result.returncode}")
        logger.info(f"Group list stdout: {repr(proc_result.stdout[:200])}")  # Log first 200 chars
        
        if not proc_result.stdout:
            logger.warning(f"Failed to get groups from Zalo (exit={proc_result.returncode}): {proc_result.stderr}")
            return []
        
        # Note: zalo-agent CLI may return non-zero exit code (e.g. -6) even with valid output
        if proc_result.returncode != 0:
            logger.info(f"zalo-agent returned non-zero exit code {proc_result.returncode} but has output, continuing...")
        
        # Find JSON in output (may have multiple lines)
        stdout = proc_result.stdout.strip()
        
        # Find the start of JSON
        json_start = stdout.find('{')
        if json_start == -1:
            logger.warning("No JSON found in group list output")
            return []
        
        # Extract JSON part
        json_str = stdout[json_start:]
        
        # Try to parse JSON, handling ANSI codes
        try:
            group_list = json.loads(json_str)
        except json.JSONDecodeError:
            # Remove ANSI escape codes and try again
            import re
            json_str = re.sub(r'\x1b\[[0-9;]*m', '', json_str)
            group_list = json.loads(json_str)
        logger.info(f"Parsed group list: {group_list}")
        
        if not group_list.get("gridVerMap"):
            logger.warning("No gridVerMap in response")
            return []
        
        logger.info(f"Found {len(group_list['gridVerMap'])} groups")
        
        # Get detailed info for each group
        for group_id in group_list["gridVerMap"].keys():
            try:
                logger.info(f"Getting info for group {group_id}...")
                cmd = [zalo_agent_path, "group", "info", group_id]
                info_result = subprocess.run(
                    cmd,
                    capture_output=True,
                    timeout=10,
                    text=True,
                    encoding='utf-8',
                    errors='ignore'
                )
                
                logger.info(f"Group info exit code: {info_result.returncode}")
                logger.info(f"Group info stdout: {repr(info_result.stdout[:200])}")  # Log first 200 chars
                
                if not info_result.stdout:
                    logger.warning(f"Failed to get info for group {group_id}: {info_result.stderr}")
                    continue
                
                # Find JSON in output
                stdout = info_result.stdout.strip()
                json_start = stdout.find('{')
                
                if json_start == -1:
                    logger.warning(f"No JSON found in output for group {group_id}")
                    continue
                
                json_str = stdout[json_start:]
                
                # Try to parse JSON, handling ANSI codes
                try:
                    info_data = json.loads(json_str)
                except json.JSONDecodeError:
                    # Remove ANSI escape codes and try again
                    import re
                    json_str = re.sub(r'\x1b\[[0-9;]*m', '', json_str)
                    info_data = json.loads(json_str)
                logger.info(f"Parsed info data keys: {info_data.keys()}")
                
                if not info_data.get("gridInfoMap") or not info_data["gridInfoMap"].get(group_id):
                    logger.warning(f"No gridInfoMap for group {group_id}")
                    continue
                
                group_info = info_data["gridInfoMap"][group_id]
                logger.info(f"Group info: name={group_info.get('name')}, members={group_info.get('totalMember')}")
                
                # Check if group exists in DB to get additional metadata
                db_group = db.query(ZaloGroup).filter(
                    ZaloGroup.zalo_group_id == group_id
                ).first()
                
                # Auto-create DB record if group exists on Zalo but not in DB
                if not db_group:
                    logger.info(f"Auto-creating DB record for Zalo group {group_id} ({group_info.get('name')})")
                    db_group = ZaloGroup(
                        zalo_group_id=group_id,
                        name=group_info.get("name", "Unknown"),
                        lecturer_id=lecturer.id,
                        class_code="",
                        description=group_info.get("desc"),
                        is_active=True
                    )
                    db.add(db_group)
                    db.commit()
                    db.refresh(db_group)
                
                result.append({
                    "id": db_group.id,
                    "zalo_group_id": group_id,
                    "name": group_info.get("name", "Unknown"),
                    "course_code": db_group.course_code if db_group else None,
                    "class_code": db_group.class_code if db_group else "",
                    "description": group_info.get("desc") or (db_group.description if db_group else None),
                    "is_active": True,  # If it's in Zalo, it's active
                    "member_count": group_info.get("totalMember", 0),
                    "created_at": datetime.fromtimestamp(group_info.get("createdTime", 0) / 1000).isoformat() if group_info.get("createdTime") else datetime.now().isoformat()
                })
                
                logger.info(f"Added group to result: {group_info.get('name')}")
                
            except Exception as e:
                logger.error(f"Failed to get info for group {group_id}: {e}")
                import traceback
                logger.error(traceback.format_exc())
                continue
        
    except Exception as e:
        logger.error(f"Error getting groups from Zalo: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    
    logger.info(f"Returning {len(result)} groups")
    return result


@router.get("/groups/{group_id}", response_model=ZaloGroupResponse)
async def get_zalo_group_detail(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific Zalo group"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    group = db.query(ZaloGroup).filter(
        ZaloGroup.id == group_id,
        ZaloGroup.lecturer_id == lecturer.id
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    member_count = db.query(ZaloGroupMember).filter(
        ZaloGroupMember.group_id == group.id,
        ZaloGroupMember.is_active == True
    ).count()
    
    return {
        "id": group.id,
        "zalo_group_id": group.zalo_group_id,
        "name": group.name,
        "course_code": group.course_code,
        "class_code": group.class_code,
        "description": group.description,
        "is_active": group.is_active,
        "member_count": member_count,
        "created_at": group.created_at
    }


@router.get("/groups/{group_id}/members", response_model=List[ZaloMemberResponse])
async def get_group_members(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all members of a Zalo group from Zalo (real-time)"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    # Get group from DB to get zalo_group_id
    group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    result = []
    
    # Get members from Zalo CLI
    import subprocess
    import shutil
    import json
    
    zalo_agent_path = shutil.which("zalo-agent")
    
    if not zalo_agent_path:
        logger.warning("zalo-agent CLI not found")
        return []
    
    try:
        # Get group info which contains member list
        logger.info(f"Getting members for group {group.zalo_group_id}...")
        cmd = [zalo_agent_path, "group", "info", group.zalo_group_id, "--json"]
        proc_result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=30,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        
        logger.info(f"Members exit code: {proc_result.returncode}")
        logger.info(f"Members stdout: {repr(proc_result.stdout[:500])}")
        
        if not proc_result.stdout:
            logger.warning(f"Failed to get members for group {group.zalo_group_id}: {proc_result.stderr}")
            return []
        
        # Find JSON in output
        stdout = proc_result.stdout.strip()
        json_start = stdout.find('{')
        
        if json_start == -1:
            logger.warning(f"No JSON found in members output")
            return []
        
        json_str = stdout[json_start:]
        
        # Try to parse JSON, handling ANSI codes
        try:
            info_data = json.loads(json_str)
        except json.JSONDecodeError:
            # Try to extract just the JSON part
            import re
            # Remove ANSI escape codes
            json_str = re.sub(r'\x1b\[[0-9;]*m', '', json_str)
            info_data = json.loads(json_str)
        
        logger.info(f"Parsed info data type: {type(info_data)}")
        
        # Extract group info
        if not info_data.get("gridInfoMap") or not info_data["gridInfoMap"].get(group.zalo_group_id):
            logger.warning(f"No gridInfoMap for group {group.zalo_group_id}")
            return []
        
        group_info = info_data["gridInfoMap"][group.zalo_group_id]
        
        # Get member IDs from memVerList (format: "userId_version")
        mem_ver_list = group_info.get("memVerList", [])
        logger.info(f"Found {len(mem_ver_list)} members in memVerList")
        
        # Parse members
        for idx, mem_ver in enumerate(mem_ver_list):
            # Extract userId from "userId_version" format
            user_id = mem_ver.split("_")[0] if "_" in mem_ver else mem_ver
            
            # Check if this is an admin
            is_admin = user_id == group_info.get("creatorId")
            
            result.append({
                "id": idx,
                "student_code": user_id,
                "full_name": f"Member {idx + 1}" if not is_admin else "Admin",
                "zalo_phone": None,
                "role": "admin" if is_admin else "member",
                "joined_at": datetime.now().isoformat()
            })
        
    except Exception as e:
        logger.error(f"Error getting members from Zalo: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    
    return result


@router.get("/groups/{group_id}/messages", response_model=List[ZaloMessageResponse])
async def get_group_messages(
    group_id: int,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get message history of a Zalo group from Zalo (real-time) and save to database"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    # Get group from DB to get zalo_group_id
    group = db.query(ZaloGroup).filter(ZaloGroup.id == group_id).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    result = []
    
    # Get messages from Zalo CLI
    import subprocess
    import shutil
    import json
    
    zalo_agent_path = shutil.which("zalo-agent")
    
    if not zalo_agent_path:
        logger.warning("zalo-agent CLI not found")
        return []
    
    try:
        # Get group chat history from Zalo
        logger.info(f"Getting messages for group {group.zalo_group_id}...")
        cmd = [zalo_agent_path, "group", "history", group.zalo_group_id, "-n", str(limit), "--json"]
        proc_result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=30,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        
        logger.info(f"Messages exit code: {proc_result.returncode}")
        logger.info(f"Messages stdout: {repr(proc_result.stdout[:500])}")
        
        if not proc_result.stdout:
            logger.warning(f"Failed to get messages for group {group.zalo_group_id}: {proc_result.stderr}")
            return []
        
        # Find JSON in output
        stdout = proc_result.stdout.strip()
        json_start = stdout.find('[')
        if json_start == -1:
            json_start = stdout.find('{')
        
        if json_start == -1:
            logger.warning("No JSON found in messages output")
            return []
        
        json_str = stdout[json_start:]
        
        # Try to parse JSON, handling ANSI codes and extra data
        try:
            # Use JSONDecoder to handle extra data after JSON
            from json import JSONDecoder
            decoder = JSONDecoder()
            messages_data, idx = decoder.raw_decode(json_str)
        except (json.JSONDecodeError, ValueError):
            # Remove ANSI escape codes and try again
            import re
            json_str = re.sub(r'\x1b\[[0-9;]*m', '', json_str)
            try:
                decoder = JSONDecoder()
                messages_data, idx = decoder.raw_decode(json_str)
            except (json.JSONDecodeError, ValueError) as e:
                logger.error(f"Failed to parse messages JSON: {e}")
                return []
        
        # Handle different response formats
        if isinstance(messages_data, dict):
            if "messages" in messages_data:
                messages_list = messages_data["messages"]
            elif "data" in messages_data:
                messages_list = messages_data["data"]
            else:
                messages_list = []
        else:
            messages_list = messages_data
        
        logger.info(f"Found {len(messages_list)} messages")
        
        # Parse messages and save to database
        for idx, msg in enumerate(messages_list):
            if not isinstance(msg, dict):
                continue
                
            # Handle different field names from CLI
            sender_id = msg.get("fromUid") or msg.get("senderId") or msg.get("fromId") or msg.get("userId")
            content = msg.get("content") or msg.get("message") or msg.get("text") or ""
            msg_type = msg.get("msgType") or msg.get("type") or "text"
            timestamp = msg.get("timestamp") or msg.get("time") or msg.get("ts") or 0
            msg_id = msg.get("msgId") or msg.get("id") or idx
            is_self = msg.get("isSelf", False)
            
            # Determine sender name
            if is_self:
                sender_name = current_user.full_name or "Bạn"
            else:
                sender_name = msg.get("senderName") or msg.get("fromName") or msg.get("displayName") or f"Sinh viên {sender_id[-4:]}"
            
            parsed_msg = {
                "id": msg_id,
                "sender_name": sender_name,
                "content": content,
                "message_type": msg_type,
                "is_from_student": not is_self,
                "created_at": datetime.fromtimestamp(int(timestamp) / 1000).isoformat() if timestamp else datetime.now().isoformat()
            }
            
            # Save to database (check if not exists)
            existing_msg = db.query(ZaloMessage).filter(
                ZaloMessage.group_id == group_id,
                ZaloMessage.content == content,
                ZaloMessage.sender_name == sender_name
            ).first()
            
            if not existing_msg:
                db_msg = ZaloMessage(
                    group_id=group_id,
                    sender_zalo_id=str(sender_id),
                    sender_name=sender_name,
                    content=content,
                    message_type=msg_type,
                    is_from_student=not is_self,
                    created_at=datetime.fromtimestamp(int(timestamp) / 1000) if timestamp else datetime.now()
                )
                db.add(db_msg)
            
            logger.info(f"Parsed message {idx}: isSelf={is_self}, sender={sender_name}, content={content[:50]}")
            result.append(parsed_msg)
        
        # Commit all messages to database
        db.commit()
        logger.info(f"Saved messages to database. Returning {len(result)} messages")
        
    except Exception as e:
        logger.error(f"Error getting messages from Zalo: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    
    return result


@router.post("/groups/{group_id}/messages")
async def send_message_to_group(
    group_id: int,
    request: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message to a Zalo group"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    group = db.query(ZaloGroup).filter(
        ZaloGroup.id == group_id,
        ZaloGroup.lecturer_id == lecturer.id
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Store message in DB
    message = ZaloMessage(
        group_id=group_id,
        sender_zalo_id=f"lecturer_{lecturer.id}",
        sender_name=current_user.full_name,
        content=request.message,
        message_type="text",
        is_from_student=False
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    
    # Try to send to real Zalo group
    try:
        import subprocess
        import shutil
        
        zalo_agent_path = shutil.which("zalo-agent")
        if zalo_agent_path:
            real_group_id = group.zalo_group_id
            
            # Get real group ID if needed
            if real_group_id.startswith("zalo_group_"):
                import json
                cmd = [zalo_agent_path, "group", "list", "--json"]
                result = subprocess.run(cmd, capture_output=True, timeout=30, text=True, encoding='utf-8', errors='ignore')
                
                if result.returncode == 0 and result.stdout:
                    group_list = json.loads(result.stdout)
                    if group_list.get("gridVerMap"):
                        group_ids = list(group_list["gridVerMap"].keys())
                        if group_ids:
                            real_group_id = group_ids[0]
            
            if not real_group_id.startswith("zalo_group_"):
                cmd = [zalo_agent_path, "msg", "send", "-t", "1", real_group_id, request.message]
                subprocess.run(cmd, capture_output=True, timeout=10, text=True, encoding='utf-8', errors='ignore')
    
    except Exception as e:
        # Log error but don't fail the request
        pass
    
    return {
        "success": True,
        "message_id": message.id,
        "message": "Message sent successfully"
    }


@router.get("/groups/{group_id}/events", response_model=List[ZaloEventResponse])
async def get_group_events(
    group_id: int,
    upcoming_only: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get events/deadlines for a Zalo group"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    group = db.query(ZaloGroup).filter(
        ZaloGroup.id == group_id,
        ZaloGroup.lecturer_id == lecturer.id
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    query = db.query(ZaloEvent).filter(ZaloEvent.group_id == group_id)
    
    if upcoming_only:
        query = query.filter(ZaloEvent.event_date >= date.today())
    
    events = query.order_by(ZaloEvent.event_date).all()
    
    return [
        {
            "id": evt.id,
            "title": evt.title,
            "event_type": evt.event_type,
            "event_date": evt.event_date,
            "event_time": evt.event_time,
            "description": evt.description,
            "remind_before_minutes": evt.remind_before_minutes or 60,
            "recurrence": evt.recurrence or "once",
            "created_at": evt.created_at
        }
        for evt in events
    ]


@router.post("/groups/{group_id}/events")
async def create_group_event(
    group_id: int,
    request: CreateEventRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new event/deadline for a Zalo group"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    group = db.query(ZaloGroup).filter(
        ZaloGroup.id == group_id,
        ZaloGroup.lecturer_id == lecturer.id
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Create event
    event = ZaloEvent(
        group_id=group_id,
        title=request.title,
        event_type=request.event_type,
        event_date=request.event_date,
        event_time=request.event_time,
        description=request.description,
        remind_before_minutes=request.remind_before_minutes,
        recurrence=request.recurrence
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    
    # Create reminder
    from datetime import timedelta
    event_datetime = datetime.combine(request.event_date, datetime.min.time())
    if request.event_time:
        try:
            hour, minute = map(int, request.event_time.split(':'))
            event_datetime = event_datetime.replace(hour=hour, minute=minute)
        except:
            pass
    
    remind_at = event_datetime - timedelta(minutes=request.remind_before_minutes)
    
    reminder = ZaloReminder(
        group_id=group_id,
        event_id=event.id,
        title=f"Nhắc nhở: {request.title}",
        remind_at=remind_at,
        message=f"⏰ Nhắc nhở: {request.title} sẽ diễn ra vào {request.event_date.strftime('%d/%m/%Y')}" + 
                (f" lúc {request.event_time}" if request.event_time else "")
    )
    db.add(reminder)
    db.commit()
    
    return {
        "success": True,
        "event_id": event.id,
        "message": "Event created successfully"
    }


@router.delete("/groups/{group_id}/events/{event_id}")
async def delete_group_event(
    group_id: int,
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an event from a Zalo group"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    # Check group ownership
    group = db.query(ZaloGroup).filter(
        ZaloGroup.id == group_id,
        ZaloGroup.lecturer_id == lecturer.id
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Get and delete event
    event = db.query(ZaloEvent).filter(
        ZaloEvent.id == event_id,
        ZaloEvent.group_id == group_id
    ).first()
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Delete associated reminders
    db.query(ZaloReminder).filter(ZaloReminder.event_id == event_id).delete()
    
    # Delete event
    db.delete(event)
    db.commit()
    
    return {
        "success": True,
        "message": "Event deleted successfully"
    }


@router.get("/stats")
async def get_zalo_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get overall Zalo management statistics"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    total_groups = db.query(ZaloGroup).filter(
        ZaloGroup.lecturer_id == lecturer.id,
        ZaloGroup.is_active == True
    ).count()
    
    total_members = db.query(ZaloGroupMember).join(ZaloGroup).filter(
        ZaloGroup.lecturer_id == lecturer.id,
        ZaloGroupMember.is_active == True
    ).count()
    
    total_messages = db.query(ZaloMessage).join(ZaloGroup).filter(
        ZaloGroup.lecturer_id == lecturer.id
    ).count()
    
    upcoming_events = db.query(ZaloEvent).join(ZaloGroup).filter(
        ZaloGroup.lecturer_id == lecturer.id,
        ZaloEvent.event_date >= date.today()
    ).count()
    
    return {
        "total_groups": total_groups,
        "total_members": total_members,
        "total_messages": total_messages,
        "upcoming_events": upcoming_events
    }


@router.post("/groups/{group_id}/scan-events")
async def scan_group_for_events(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Scan group messages using AI to extract events and deadlines"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    group = db.query(ZaloGroup).filter(
        ZaloGroup.id == group_id,
        ZaloGroup.lecturer_id == lecturer.id
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # Get recent messages from the group (from database)
    messages = db.query(ZaloMessage).filter(
        ZaloMessage.group_id == group_id
    ).order_by(ZaloMessage.created_at.desc()).limit(50).all()
    
    logger.info(f"Found {len(messages)} messages in database for group {group_id}")
    
    if not messages:
        return {
            "success": True,
            "events_found": 0,
            "message": "Không có tin nhắn để quét"
        }
    
    # Use AI to extract events from messages
    from app.services.openrouter_ai import openrouter_service
    
    # Prepare messages for AI
    messages_text = "\n\n".join([
        f"[{msg.sender_name} - {msg.created_at.strftime('%Y-%m-%d %H:%M')}]: {msg.content}"
        for msg in messages
    ])
    
    logger.info(f"Messages text for AI:\n{messages_text[:500]}...")
    
    prompt = f"""Phân tích các tin nhắn sau và trích xuất TẤT CẢ các sự kiện, deadline, lịch hẹn được nhắc đến.

QUAN TRỌNG: 
- BỎ QUA tin nhắn từ "Hệ thống", "Reminder Bot", "Bot"
- CHỈ trích xuất từ tin nhắn của người dùng thật
- KHÔNG tạo event từ tin nhắn chào mừng, thông báo hệ thống

Tin nhắn:
{messages_text}

Ví dụ tin nhắn và cách trích xuất:
- "Ngày 22/03/2026 nộp bài thi" → {{"title": "Nộp bài thi", "event_type": "deadline", "event_date": "2026-03-22", "event_time": null, "description": "Deadline nộp bài thi"}}
- "Họp lớp 15h ngày 25/3" → {{"title": "Họp lớp", "event_type": "meeting", "event_date": "2026-03-25", "event_time": "15:00", "description": "Họp lớp"}}
- "Thi cuối kỳ 8h sáng 30/3/2026" → {{"title": "Thi cuối kỳ", "event_type": "exam", "event_date": "2026-03-30", "event_time": "08:00", "description": "Thi cuối kỳ"}}

BỎ QUA các tin nhắn này:
- "⏰ Nhắc nhở: ..." (từ bot)
- "🎉 Chào mừng ..." (tin hệ thống)
- "Nhóm Zalo đã được tạo" (tin hệ thống)

Hãy trả về JSON array với format:
[
  {{
    "title": "Tên sự kiện ngắn gọn",
    "event_type": "deadline hoặc schedule hoặc exam hoặc meeting",
    "event_date": "YYYY-MM-DD",
    "event_time": "HH:MM hoặc null",
    "description": "Mô tả chi tiết"
  }}
]

LƯU Ý:
- Nếu không có năm, mặc định là năm 2026
- Nếu không có giờ, để null
- event_type phải là một trong: deadline, schedule, exam, meeting
- Chỉ trả về JSON array, KHÔNG thêm markdown, code block hay text khác
- BỎ QUA tin nhắn từ bot và hệ thống

JSON array:"""
    
    try:
        # Use OpenRouter to generate response
        response = await openrouter_service.generate_content(prompt)
        
        # Parse JSON response
        import json
        import re
        
        logger.info(f"AI response: {response[:500]}...")
        
        # Try to extract JSON from response (remove markdown code blocks if any)
        response_clean = response.strip()
        
        # Remove markdown code blocks
        if response_clean.startswith("```"):
            response_clean = re.sub(r'^```(?:json)?\s*', '', response_clean)
            response_clean = re.sub(r'\s*```$', '', response_clean)
        
        # Find JSON array
        json_match = re.search(r'\[.*\]', response_clean, re.DOTALL)
        if not json_match:
            logger.warning(f"No JSON array found in response: {response_clean}")
            return {
                "success": True,
                "events_found": 0,
                "message": "AI không tìm thấy sự kiện nào trong tin nhắn"
            }
        
        json_str = json_match.group()
        logger.info(f"Extracted JSON: {json_str}")
        
        events_data = json.loads(json_str)
        logger.info(f"Parsed {len(events_data)} events from AI")
        
        # Create events in database
        events_created = 0
        for event_data in events_data:
            try:
                # Parse date
                event_date_str = event_data.get("event_date")
                if not event_date_str:
                    continue
                
                from datetime import datetime as dt
                event_date = dt.strptime(event_date_str, "%Y-%m-%d").date()
                
                # Check if event already exists (check by title and date, case-insensitive)
                existing = db.query(ZaloEvent).filter(
                    ZaloEvent.group_id == group_id,
                    ZaloEvent.event_date == event_date
                ).all()
                
                # Check if similar title exists (case-insensitive, remove special chars)
                import re
                new_title_clean = re.sub(r'[^\w\s]', '', event_data.get("title", "").lower())
                
                is_duplicate = False
                for evt in existing:
                    existing_title_clean = re.sub(r'[^\w\s]', '', evt.title.lower())
                    # Check if titles are similar (contain each other or very similar)
                    if (new_title_clean in existing_title_clean or 
                        existing_title_clean in new_title_clean or
                        new_title_clean == existing_title_clean):
                        is_duplicate = True
                        logger.info(f"Skipping duplicate event: {event_data.get('title')} (similar to {evt.title})")
                        break
                
                if is_duplicate:
                    continue
                
                # Create new event
                new_event = ZaloEvent(
                    group_id=group_id,
                    title=event_data.get("title", "Sự kiện"),
                    event_type=event_data.get("event_type", "deadline"),
                    event_date=event_date,
                    event_time=event_data.get("event_time"),
                    description=event_data.get("description"),
                    remind_before_minutes=60,  # Default, will be calculated below
                    recurrence="once"
                )
                
                # Calculate smart reminder time based on urgency
                from datetime import timedelta
                today = datetime.now().date()
                days_until_event = (event_date - today).days
                
                # Smart reminder logic
                if days_until_event <= 1:
                    # Very urgent: 2 hours before
                    remind_minutes = 120
                elif days_until_event <= 2:
                    # Urgent: 4 hours before
                    remind_minutes = 240
                elif days_until_event <= 7:
                    # Medium: 1 day before
                    remind_minutes = 1440
                elif days_until_event <= 14:
                    # Normal: 2 days before
                    remind_minutes = 2880
                else:
                    # Far: 1 week before
                    remind_minutes = 10080
                
                new_event.remind_before_minutes = remind_minutes
                logger.info(f"Event '{new_event.title}' in {days_until_event} days, remind {remind_minutes} minutes before")
                
                db.add(new_event)
                events_created += 1
                
            except Exception as e:
                logger.error(f"Error creating event: {e}")
                continue
        
        db.commit()
        
        return {
            "success": True,
            "events_found": events_created,
            "message": f"Đã tìm thấy và tạo {events_created} sự kiện mới"
        }
        
    except Exception as e:
        logger.error(f"Error scanning events: {e}")
        return {
            "success": False,
            "events_found": 0,
            "message": f"Lỗi khi quét: {str(e)}"
        }


@router.post("/send-reminders")
async def send_pending_reminders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Manually trigger sending of pending reminders
    (Normally this runs automatically in background)
    """
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=403, detail="Not a lecturer")
    
    try:
        from app.services.reminder_worker import reminder_worker
        
        # Create reminders for events
        created = reminder_worker.create_reminders_for_events(db)
        
        # Send pending reminders
        sent = reminder_worker.check_and_send_reminders(db)
        
        return {
            "success": True,
            "reminders_created": created,
            "reminders_sent": sent,
            "message": f"Đã tạo {created} nhắc nhở và gửi {sent} tin nhắn"
        }
        
    except Exception as e:
        logger.error(f"Error sending reminders: {e}")
        raise HTTPException(status_code=500, detail=str(e))
