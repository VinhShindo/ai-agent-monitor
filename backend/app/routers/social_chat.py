"""
Social Chat API Routes
Group chat endpoints
"""

from typing import List, Optional, Dict
import logging
import asyncio
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from pydantic import BaseModel

logger = logging.getLogger(__name__)

from app.database import get_db
from app.services.auth import get_current_user
from app.models.user import User
from app.models.social_chat import GroupType, GroupVisibility, MessageType, ChatMessage, ChatGroup
from app.services.social_chat_service import (
    ChatGroupService,
    ChatMessageService,
    ChatAIService
)
from app.services.auto_join_service import auto_join_user_to_groups
from app.agents.orchestrator import multi_agent_system


router = APIRouter(prefix="/social/chat", tags=["social_chat"])


# ============= WebSocket Manager =============

class ConnectionManager:
    """Quản lý WebSocket connections và presence tracking"""
    
    def __init__(self):
        self.active_connections: Dict[int, List[tuple[WebSocket, int]]] = {}  # group_id -> [(ws, user_id)]
        self.user_groups: Dict[int, set] = {}  # user_id -> {group_id}
    
    async def connect(self, websocket: WebSocket, group_id: int, user_id: int):
        await websocket.accept()
        if group_id not in self.active_connections:
            self.active_connections[group_id] = []
        self.active_connections[group_id].append((websocket, user_id))
        
        # Track user groups
        if user_id not in self.user_groups:
            self.user_groups[user_id] = set()
        self.user_groups[user_id].add(group_id)
        
        logger.info(f"✅ User {user_id} connected to group {group_id}. Total in group: {len(self.active_connections[group_id])}")
        
        # Broadcast presence
        await self.broadcast(group_id, {
            "type": "user_online",
            "user_id": user_id
        })
    
    def disconnect(self, websocket: WebSocket, group_id: int, user_id: int):
        if group_id in self.active_connections:
            before_count = len(self.active_connections[group_id])
            self.active_connections[group_id] = [
                (ws, uid) for ws, uid in self.active_connections[group_id] 
                if ws != websocket
            ]
            after_count = len(self.active_connections[group_id])
            logger.info(f"❌ User {user_id} disconnected from group {group_id}. Before: {before_count}, After: {after_count}")
        
        # Update user groups
        if user_id in self.user_groups:
            self.user_groups[user_id].discard(group_id)
            if not self.user_groups[user_id]:
                del self.user_groups[user_id]
                logger.info(f"👋 User {user_id} is now OFFLINE (no active connections)")
    
    def is_user_online(self, user_id: int) -> bool:
        """Check if user has any active WebSocket connections"""
        is_online = user_id in self.user_groups
        logger.debug(f"🔍 Checking user {user_id} online status: {is_online}")
        return is_online
    
    def get_online_users(self, group_id: int) -> set:
        """Get set of online user IDs in a group"""
        if group_id not in self.active_connections:
            return set()
        return {user_id for _, user_id in self.active_connections[group_id]}
    
    async def broadcast(self, group_id: int, message: dict):
        if group_id in self.active_connections:
            for connection, _ in self.active_connections[group_id]:
                try:
                    await connection.send_json(message)
                except:
                    pass


manager = ConnectionManager()



# ============= Schemas =============

class CreateGroupRequest(BaseModel):
    name: str
    description: Optional[str

] = None
    group_type: str  # university, cohort, class, course, club
    visibility: str = "public"  # public, restricted, private
    enable_ai_bot: bool = True
    max_members: Optional[int] = None
    tags: Optional[List[str]] = None


class SendMessageRequest(BaseModel):
    content: str
    message_type: str = "text"  # text, image, file, code, announcement
    parent_message_id: Optional[int] = None
    attachments: Optional[List[dict]] = None
    mentions: Optional[List[dict]] = None


class ReactMessageRequest(BaseModel):
    emoji: str  # 👍, ❤️, 😂, 🎉, etc.


# ============= Auto-join & Discovery =============

@router.post("/auto-join")
async def auto_join_groups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Tự động join user vào các groups phù hợp:
    - Students: DNU General + Cohort groups + Student Support
    - Staff/Admin: DNU General + Announcements
    - Lecturers: DNU General
    
    Called automatically when user first accesses Social Chat
    """
    joined_groups = auto_join_user_to_groups(db, current_user)
    
    return {
        "success": True,
        "message": f"Joined {len(joined_groups)} groups",
        "groups": [
            {
                "id": g.id,
                "name": g.name,
                "slug": g.slug,
                "group_type": g.group_type.value if hasattr(g.group_type, 'value') else g.group_type,
            }
            for g in joined_groups
        ]
    }


# ============= Group Management =============

@router.post("/groups")
async def create_group(
    request: CreateGroupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Tạo group chat mới
    
    **Group Types:**
    - university: Toàn trường
    - cohort: Theo khóa
    - class: Lớp hành chính
    - course: Môn học
    - club: CLB, sở thích
    - project: Nhóm dự án
    """
    
    try:
        group_type = GroupType[request.group_type.upper()]
        visibility = GroupVisibility[request.visibility.upper()]
    except KeyError:
        raise HTTPException(400, "Invalid group_type or visibility")
    
    # Check permissions
    if group_type == GroupType.UNIVERSITY:
        # Only admin/staff can create university-wide groups
        if current_user.role not in ["admin", "staff"]:
            raise HTTPException(403, "Only admin can create university-wide groups")
    
    group = ChatGroupService.create_group(
        db=db,
        creator_id=current_user.id,
        name=request.name,
        description=request.description,
        group_type=group_type,
        visibility=visibility,
        enable_ai_bot=request.enable_ai_bot,
        max_members=request.max_members,
        tags=request.tags
    )
    
    return {
        "success": True,
        "group": {
            "id": group.id,
            "name": group.name,
            "slug": group.slug,
            "description": group.description,
            "group_type": group.group_type.value,
            "visibility": group.visibility.value,
            "member_count": group.member_count
        }
    }


@router.get("/groups")
async def get_my_groups(
    group_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lấy danh sách groups mà user tham gia"""
    
    gtype = None
    if group_type:
        try:
            gtype = GroupType[group_type.upper()]
        except KeyError:
            raise HTTPException(400, "Invalid group_type")
    
    groups = ChatGroupService.get_groups_for_user(
        db=db,
        user_id=current_user.id,
        group_type=gtype
    )
    
    return {
        "success": True,
        "groups": groups,
        "count": len(groups)
    }


@router.get("/groups/discover")
async def discover_groups(
    query: Optional[str] = None,
    group_type: Optional[str] = None,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Tìm kiếm groups công khai"""
    
    gtype = None
    if group_type:
        try:
            gtype = GroupType[group_type.upper()]
        except KeyError:
            raise HTTPException(400, "Invalid group_type")
    
    groups = ChatGroupService.search_public_groups(
        db=db,
        query=query,
        group_type=gtype,
        limit=limit
    )
    
    return {
        "success": True,
        "groups": [
            {
                "id": g.id,
                "name": g.name,
                "slug": g.slug,
                "description": g.description,
                "avatar_url": g.avatar_url,
                "group_type": g.group_type.value,
                "visibility": g.visibility.value,
                "member_count": g.member_count,
                "message_count": g.message_count,
                "tags": g.tags
            }
            for g in groups
        ]
    }


@router.post("/groups/{group_id}/join")
async def join_group(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Join vào group"""
    
    try:
        member = ChatGroupService.join_group(
            db=db,
            group_id=group_id,
            user_id=current_user.id
        )
        
        return {
            "success": True,
            "member": {
                "group_id": member.group_id,
                "role": member.role.value,
                "joined_at": member.joined_at.isoformat()
            }
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/groups/{group_id}/leave")
async def leave_group(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Rời khỏi group"""
    
    from app.models.social_chat import ChatGroupMember, MemberRole
    
    member = db.query(ChatGroupMember).filter(
        ChatGroupMember.group_id == group_id,
        ChatGroupMember.user_id == current_user.id
    ).first()
    
    if not member:
        raise HTTPException(404, "You are not a member of this group")
    
    if member.role == MemberRole.OWNER:
        raise HTTPException(400, "Owner cannot leave group. Transfer ownership first.")
    
    # Create system message
    ChatMessageService.create_system_message(
        db=db,
        group_id=group_id,
        content=f"**{current_user.full_name} left the group**",
        user_id=current_user.id
    )
    
    db.delete(member)
    
    # Update group stats
    from app.models.social_chat import ChatGroup
    group = db.query(ChatGroup).filter(ChatGroup.id == group_id).first()
    if group:
        group.member_count -= 1
    
    db.commit()
    
    return {"success": True, "message": "Left group successfully"}


@router.get("/groups/{group_id}/members")
async def get_group_members(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get list of members in a group"""
    from app.models.social_chat import ChatGroupMember
    
    # Check if user is member
    user_member = db.query(ChatGroupMember).filter(
        ChatGroupMember.group_id == group_id,
        ChatGroupMember.user_id == current_user.id
    ).first()
    
    if not user_member:
        raise HTTPException(403, "You are not a member of this group")
    
    # Get all members
    members = db.query(ChatGroupMember).filter(
        ChatGroupMember.group_id == group_id,
        ChatGroupMember.is_banned == False
    ).order_by(ChatGroupMember.role, ChatGroupMember.joined_at).all()
    
    result = []
    for member in members:
        user = db.query(User).filter(User.id == member.user_id).first()
        if user:
            result.append({
                "id": member.id,
                "user": {
                    "id": user.id,
                    "full_name": user.full_name,
                    "email": user.email,
                },
                "role": member.role.value if hasattr(member.role, 'value') else str(member.role),
                "joined_at": member.joined_at.isoformat() if member.joined_at else None,
                "is_online": manager.is_user_online(user.id),
                "message_count": member.message_count,
            })
    
    return {
        "success": True,
        "members": result,
        "count": len(result)
    }


# ============= Messaging =============

@router.get("/groups/{group_id}/messages")
async def get_messages(
    group_id: int,
    limit: int = 50,
    before_id: Optional[int] = None,
    after_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lấy tin nhắn trong group"""
    
    try:
        messages = ChatMessageService.get_messages(
            db=db,
            group_id=group_id,
            user_id=current_user.id,
            limit=limit,
            before_id=before_id,
            after_id=after_id
        )
        
        return {
            "success": True,
            "messages": messages,
            "count": len(messages)
        }
    except ValueError as e:
        raise HTTPException(403, str(e))


# ============= AI Command Handler =============

async def handle_ai_command(
    db: Session,
    group_id: int,
    user_message: str,
    current_user: User
):
    """
    Xử lý lệnh /ai trong chat:
    1. Lấy lịch sử chat của group
    2. Gửi vào AI agent
    3. Post response vào chat
    4. Broadcast qua WebSocket
    """
    try:
        # Remove /ai prefix and get actual question
        question = user_message.replace("/ai", "").strip()
        if not question:
            return {
                "success": False,
                "error": "Vui lòng nhập câu hỏi sau /ai"
            }
        
        # Get group info
        group = db.query(ChatGroup).filter(ChatGroup.id == group_id).first()
        if not group:
            return {"success": False, "error": "Group not found"}
        
        # Get recent chat history (last 20 messages)
        recent_messages = db.query(ChatMessage).filter(
            ChatMessage.group_id == group_id,
            ChatMessage.is_deleted == False
        ).order_by(ChatMessage.created_at.desc()).limit(20).all()
        
        # Build context from chat history
        chat_history = []
        for msg in reversed(recent_messages):  # Oldest first
            user = db.query(User).filter(User.id == msg.user_id).first()
            if user:
                chat_history.append(f"{user.full_name}: {msg.content}")
        
        context_text = "\\n".join(chat_history) if chat_history else "Chưa có lịch sử chat."
        
        # Build context for AI
        context = {
            "chat_history": context_text,
            "group_name": group.name,
            "group_type": group.group_type.value if hasattr(group.group_type, 'value') else str(group.group_type),
            "user_name": current_user.full_name,
            "question": question
        }
        
        logger.info(f"🤖 AI command triggered by {current_user.full_name} in group {group.name}")
        logger.info(f"📝 Question: {question}")
        logger.info(f"📚 Context: {len(chat_history)} messages")
        
        # Call AI agent (non-streaming for simplicity)
        full_response = ""
        agent_used = "unknown"
        
        async for event in multi_agent_system.process_stream(
            message=f"Dựa trên lịch sử chat sau:\\n\\n{context_text}\\n\\nCâu hỏi: {question}",
            context=context,
            preferred_agent=None,  # Let system choose
            model_preference=None,
            db=db
        ):
            if event.get("type") == "routing":
                agent_used = event.get("agent", "unknown")
            elif event.get("type") == "answer":
                full_response = event.get("content", "")
        
        if not full_response:
            full_response = "Xin lỗi, AI không thể trả lời câu hỏi này."
        
        logger.info(f"✅ AI response generated by {agent_used}: {len(full_response)} chars")
        
        # Post AI response as a new message
        ai_message = ChatMessageService.send_message(
            db=db,
            group_id=group_id,
            user_id=current_user.id,  # Still attribute to the user who asked
            content=full_response,  # Pure content without prefix
            message_type=MessageType.TEXT,
            parent_message_id=None,
            attachments=None,
            mentions=None
        )
        
        # Mark as AI-generated
        ai_message.ai_processed = True
        ai_message.ai_category = agent_used  # Store agent name
        db.commit()
        
        # Broadcast to WebSocket with AI metadata
        await manager.broadcast(group_id, {
            "type": "new_message",
            "message": {
                "id": ai_message.id,
                "content": ai_message.content,
                "user": {
                    "id": current_user.id,
                    "full_name": current_user.full_name,
                    "email": current_user.email
                },
                "created_at": ai_message.created_at.isoformat(),
                "reactions": {},
                "is_pinned": False,
                "attachments": [],
                "is_ai": True,  # Metadata for AI message
                "ai_agent": agent_used  # Agent type for badge
            }
        })
        
        return {
            "success": True,
            "ai_response": full_response,
            "agent_used": agent_used
        }
        
    except Exception as e:
        logger.error(f"❌ Error in AI command handler: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


@router.post("/groups/{group_id}/messages")
async def send_message(
    group_id: int,
    request: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Gửi tin nhắn vào group"""
    
    try:
        msg_type = MessageType[request.message_type.upper()]
    except KeyError:
        raise HTTPException(400, "Invalid message_type")
    
    try:
        # Check if message starts with /ai command
        is_ai_command = request.content.strip().startswith("/ai")
        
        # Send the user's message first
        message = ChatMessageService.send_message(
            db=db,
            group_id=group_id,
            user_id=current_user.id,
            content=request.content,
            message_type=msg_type,
            parent_message_id=request.parent_message_id,
            attachments=request.attachments,
            mentions=request.mentions
        )
        
        # Broadcast user message to WebSocket clients
        await manager.broadcast(group_id, {
            "type": "new_message",
            "message": {
                "id": message.id,
                "content": message.content,
                "user": {
                    "id": current_user.id,
                    "full_name": current_user.full_name,
                    "email": current_user.email
                },
                "created_at": message.created_at.isoformat(),
                "reactions": {},
                "is_pinned": message.is_pinned,
                "attachments": message.attachments or []
            }
        })
        
        # If /ai command, process with AI (don't await, run in background)
        if is_ai_command:
            # Run AI handler in background
            asyncio.create_task(
                handle_ai_command(db, group_id, request.content, current_user)
            )
        else:
            # Process with AI (async) for sentiment/category
            ai_result = await ChatAIService.process_message_with_ai(db, message)
        
        return {
            "success": True,
            "message": {
                "id": message.id,
                "content": message.content,
                "created_at": message.created_at.isoformat(),
                "ai_sentiment": message.ai_sentiment,
                "ai_category": message.ai_category
            }
        }
    except ValueError as e:
        raise HTTPException(403, str(e))


@router.post("/messages/{message_id}/react")
async def react_to_message(
    message_id: int,
    request: ReactMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """React emoji vào tin nhắn"""
    
    try:
        added = ChatMessageService.react_to_message(
            db=db,
            message_id=message_id,
            user_id=current_user.id,
            emoji=request.emoji
        )
        
        return {
            "success": True,
            "action": "added" if added else "removed",
            "emoji": request.emoji
        }
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.delete("/messages/{message_id}")
async def delete_message(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Xóa tin nhắn"""
    
    from app.models.social_chat import ChatMessage
    
    message = db.query(ChatMessage).filter(ChatMessage.id == message_id).first()
    if not message:
        raise HTTPException(404, "Message not found")
    
    # Check permission
    if message.user_id != current_user.id:
        # Check if admin/moderator
        from app.models.social_chat import ChatGroupMember
        member = db.query(ChatGroupMember).filter(
            ChatGroupMember.group_id == message.group_id,
            ChatGroupMember.user_id == current_user.id
        ).first()
        
        if not member or not member.can_delete_messages:
            raise HTTPException(403, "You don't have permission to delete this message")
    
    message.is_deleted = True
    message.content = "[Message deleted]"
    db.commit()
    
    return {"success": True}


# ============= WebSocket Endpoint =============

@router.websocket("/ws/{group_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    group_id: int,
    token: str,
    db: Session = Depends(get_db)
):
    """
    WebSocket endpoint cho real-time messaging
    
    Usage:
    ```javascript
    const ws = new WebSocket('ws://localhost:11620/social/chat/ws/123?token=YOUR_TOKEN');
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log('New message:', data);
    };
    ```
    """
    
    # Verify token and get user
    from app.services.auth import decode_token
    token_data = decode_token(token)
    if not token_data:
        await websocket.close(code=1008, reason="Invalid token")
        return
    
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if not user:
        await websocket.close(code=1008, reason="User not found")
        return
    
    # Connect with user_id for presence tracking
    await manager.connect(websocket, group_id, user.id)
    
    try:
        while True:
            data = await websocket.receive_json()
            
            # Handle different message types
            if data.get("type") == "typing":
                # Broadcast typing indicator
                await manager.broadcast(group_id, {
                    "type": "typing",
                    "user_id": user.id,
                    "user_name": user.full_name
                })
    
    except WebSocketDisconnect:
        pass
    finally:
        # Always disconnect and broadcast offline status
        manager.disconnect(websocket, group_id, user.id)
        
        # Broadcast user offline to remaining users in group
        await manager.broadcast(group_id, {
            "type": "user_offline",
            "user_id": user.id
        })


# ============= Statistics =============

@router.get("/stats")
async def get_chat_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lấy thống kê về chat activity"""
    
    from app.models.social_chat import ChatGroup, ChatGroupMember, ChatMessage
    from sqlalchemy import func
    
    # Total groups user is in
    total_groups = db.query(func.count(ChatGroupMember.id)).filter(
        ChatGroupMember.user_id == current_user.id
    ).scalar()
    
    # Total messages sent
    total_messages = db.query(func.count(ChatMessage.id)).filter(
        ChatMessage.user_id == current_user.id
    ).scalar()
    
    # Total unread messages
    total_unread = db.query(func.sum(ChatGroupMember.unread_count)).filter(
        ChatGroupMember.user_id == current_user.id
    ).scalar() or 0
    
    return {
        "success": True,
        "stats": {
            "total_groups": total_groups,
            "total_messages_sent": total_messages,
            "total_unread": total_unread
        }
    }
