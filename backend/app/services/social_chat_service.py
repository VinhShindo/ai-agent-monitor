"""
Social Chat Service
Xử lý logic cho group chat system
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from datetime import datetime, timedelta

from app.models.social_chat import (
    ChatGroup, ChatGroupMember, ChatMessage, MessageReaction,
    ChatPoll, ChatInvitation,
    GroupType, GroupVisibility, MemberRole, MessageType
)
from app.models.user import User


class ChatGroupService:
    """Service for group management"""
    
    @staticmethod
    def create_group(
        db: Session,
        creator_id: int,
        name: str,
        group_type: GroupType,
        description: str = None,
        visibility: GroupVisibility = GroupVisibility.PUBLIC,
        **kwargs
    ) -> ChatGroup:
        """Tạo group mới"""
        
        # Generate slug from name
        slug = name.lower().replace(" ", "-").replace("_", "-")
        
        # Check if slug exists
        existing = db.query(ChatGroup).filter(ChatGroup.slug == slug).first()
        if existing:
            # Add random suffix
            import random
            slug = f"{slug}-{random.randint(1000, 9999)}"
        
        # Create group
        group = ChatGroup(
            name=name,
            slug=slug,
            description=description,
            group_type=group_type,
            visibility=visibility,
            **kwargs
        )
        db.add(group)
        db.flush()
        
        # Add creator as owner
        member = ChatGroupMember(
            group_id=group.id,
            user_id=creator_id,
            role=MemberRole.OWNER,
            can_delete_messages=True,
            can_ban_members=True
        )
        db.add(member)
        
        group.member_count = 1
        db.commit()
        db.refresh(group)
        
        return group
    
    @staticmethod
    def join_group(
        db: Session,
        group_id: int,
        user_id: int,
        role: MemberRole = MemberRole.MEMBER
    ) -> ChatGroupMember:
        """Join vào group"""
        
        group = db.query(ChatGroup).filter(ChatGroup.id == group_id).first()
        if not group:
            raise ValueError("Group not found")
        
        if not group.is_active:
            raise ValueError("Group is not active")
        
        # Check if already member
        existing = db.query(ChatGroupMember).filter(
            ChatGroupMember.group_id == group_id,
            ChatGroupMember.user_id == user_id
        ).first()
        
        if existing:
            if existing.is_banned:
                raise ValueError("You are banned from this group")
            return existing
        
        # Check visibility
        if group.visibility == GroupVisibility.PRIVATE:
            # Need invitation
            invitation = db.query(ChatInvitation).filter(
                ChatInvitation.group_id == group_id,
                ChatInvitation.invitee_id == user_id,
                ChatInvitation.status == "pending"
            ).first()
            
            if not invitation:
                raise ValueError("You need an invitation to join this group")
        
        # Check max members
        if group.max_members and group.member_count >= group.max_members:
            raise ValueError("Group is full")
        
        # Add member
        member = ChatGroupMember(
            group_id=group_id,
            user_id=user_id,
            role=role
        )
        db.add(member)
        
        # Update group stats
        group.member_count += 1
        
        # Create system message
        ChatMessageService.create_system_message(
            db=db,
            group_id=group_id,
            content=f"**New member joined the group**",
            user_id=user_id
        )
        
        db.commit()
        db.refresh(member)
        
        return member
    
    @staticmethod
    def get_groups_for_user(
        db: Session,
        user_id: int,
        group_type: Optional[GroupType] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Lấy danh sách groups mà user tham gia"""
        
        query = db.query(ChatGroup).join(ChatGroupMember).filter(
            ChatGroupMember.user_id == user_id,
            ChatGroupMember.is_banned == False,
            ChatGroup.is_active == True
        )
        
        if group_type:
            query = query.filter(ChatGroup.group_type == group_type)
        
        groups = query.order_by(desc(ChatGroup.last_activity_at)).limit(limit).all()
        
        result = []
        for group in groups:
            # Get member info
            member = db.query(ChatGroupMember).filter(
                ChatGroupMember.group_id == group.id,
                ChatGroupMember.user_id == user_id
            ).first()
            
            result.append({
                "id": group.id,
                "name": group.name,
                "slug": group.slug,
                "description": group.description,
                "avatar_url": group.avatar_url,
                "group_type": group.group_type.value,
                "visibility": group.visibility.value,
                "member_count": group.member_count,
                "message_count": group.message_count,
                "last_activity_at": group.last_activity_at.isoformat() if group.last_activity_at else None,
                "my_role": member.role.value if member else None,
                "unread_count": member.unread_count if member else 0,
                "is_muted": member.is_muted if member else False
            })
        
        return result
    
    @staticmethod
    def search_public_groups(
        db: Session,
        query: str = None,
        group_type: Optional[GroupType] = None,
        limit: int = 20
    ) -> List[ChatGroup]:
        """Tìm kiếm groups công khai"""
        
        filters = [
            ChatGroup.is_active == True,
            or_(
                ChatGroup.visibility == GroupVisibility.PUBLIC,
                ChatGroup.visibility == GroupVisibility.RESTRICTED
            )
        ]
        
        if query:
            filters.append(
                or_(
                    ChatGroup.name.ilike(f"%{query}%"),
                    ChatGroup.description.ilike(f"%{query}%")
                )
            )
        
        if group_type:
            filters.append(ChatGroup.group_type == group_type)
        
        groups = db.query(ChatGroup).filter(and_(*filters)).order_by(
            desc(ChatGroup.member_count),
            desc(ChatGroup.last_activity_at)
        ).limit(limit).all()
        
        return groups


class ChatMessageService:
    """Service for messaging"""
    
    @staticmethod
    def send_message(
        db: Session,
        group_id: int,
        user_id: int,
        content: str,
        message_type: MessageType = MessageType.TEXT,
        parent_message_id: Optional[int] = None,
        attachments: Optional[List[Dict]] = None,
        mentions: Optional[List[Dict]] = None
    ) -> ChatMessage:
        """Gửi tin nhắn"""
        
        # Check if user is member
        member = db.query(ChatGroupMember).filter(
            ChatGroupMember.group_id == group_id,
            ChatGroupMember.user_id == user_id,
            ChatGroupMember.is_banned == False
        ).first()
        
        if not member or not member.can_post:
            raise ValueError("You don't have permission to post in this group")
        
        # Create message
        message = ChatMessage(
            group_id=group_id,
            user_id=user_id,
            content=content,
            message_type=message_type,
            parent_message_id=parent_message_id,
            attachments=attachments,
            mentions=mentions
        )
        db.add(message)
        db.flush()
        
        # Update stats
        group = db.query(ChatGroup).filter(ChatGroup.id == group_id).first()
        group.message_count += 1
        group.last_activity_at = datetime.utcnow()
        
        member.message_count += 1
        member.last_message_at = datetime.utcnow()
        
        # If reply, update parent thread count
        if parent_message_id:
            parent = db.query(ChatMessage).filter(ChatMessage.id == parent_message_id).first()
            if parent:
                parent.thread_count += 1
        
        # Update unread count for other members
        db.query(ChatGroupMember).filter(
            ChatGroupMember.group_id == group_id,
            ChatGroupMember.user_id != user_id,
            ChatGroupMember.is_muted == False
        ).update({"unread_count": ChatGroupMember.unread_count + 1})
        
        # Update mention count for mentioned users
        if mentions:
            mentioned_ids = [m.get("user_id") for m in mentions if m.get("user_id")]
            db.query(ChatGroupMember).filter(
                ChatGroupMember.group_id == group_id,
                ChatGroupMember.user_id.in_(mentioned_ids)
            ).update({"mention_count": ChatGroupMember.mention_count + 1})
        
        db.commit()
        db.refresh(message)
        
        return message
    
    @staticmethod
    def get_messages(
        db: Session,
        group_id: int,
        user_id: int,
        limit: int = 50,
        before_id: Optional[int] = None,
        after_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Lấy tin nhắn trong group"""
        
        # Check if user is member
        member = db.query(ChatGroupMember).filter(
            ChatGroupMember.group_id == group_id,
            ChatGroupMember.user_id == user_id
        ).first()
        
        if not member:
            raise ValueError("You are not a member of this group")
        
        query = db.query(ChatMessage).filter(
            ChatMessage.group_id == group_id,
            ChatMessage.is_deleted == False
        )
        
        # Pagination
        if before_id:
            query = query.filter(ChatMessage.id < before_id)
        if after_id:
            query = query.filter(ChatMessage.id > after_id)
        
        messages = query.order_by(desc(ChatMessage.created_at)).limit(limit).all()
        
        # Format response
        result = []
        for msg in messages:
            user = db.query(User).filter(User.id == msg.user_id).first()
            
            result.append({
                "id": msg.id,
                "content": msg.content,
                "message_type": msg.message_type.value,
                "user": {
                    "id": user.id,
                    "full_name": user.full_name,
                    "email": user.email
                },
                "attachments": msg.attachments,
                "mentions": msg.mentions,
                "reactions": msg.reactions,
                "reaction_count": msg.reaction_count,
                "thread_count": msg.thread_count,
                "is_edited": msg.is_edited,
                "is_pinned": msg.is_pinned,
                "created_at": msg.created_at.isoformat(),
                "parent_message_id": msg.parent_message_id
            })
        
        # Mark as read
        member.last_read_at = datetime.utcnow()
        member.unread_count = 0
        db.commit()
        
        return result
    
    @staticmethod
    def react_to_message(
        db: Session,
        message_id: int,
        user_id: int,
        emoji: str
    ) -> bool:
        """React emoji vào tin nhắn"""
        
        message = db.query(ChatMessage).filter(ChatMessage.id == message_id).first()
        if not message:
            raise ValueError("Message not found")
        
        # Check if already reacted
        existing = db.query(MessageReaction).filter(
            MessageReaction.message_id == message_id,
            MessageReaction.user_id == user_id,
            MessageReaction.emoji == emoji
        ).first()
        
        if existing:
            # Remove reaction
            db.delete(existing)
            removed = True
        else:
            # Add reaction
            reaction = MessageReaction(
                message_id=message_id,
                user_id=user_id,
                emoji=emoji
            )
            db.add(reaction)
            removed = False
        
        # Update message reactions JSON
        reactions = message.reactions or {}
        if emoji not in reactions:
            reactions[emoji] = []
        
        if removed:
            if user_id in reactions[emoji]:
                reactions[emoji].remove(user_id)
            if not reactions[emoji]:
                del reactions[emoji]
        else:
            if user_id not in reactions[emoji]:
                reactions[emoji].append(user_id)
        
        message.reactions = reactions
        message.reaction_count = sum(len(v) for v in reactions.values())
        
        db.commit()
        
        return not removed
    
    @staticmethod
    def create_system_message(
        db: Session,
        group_id: int,
        content: str,
        user_id: Optional[int] = None
    ) -> ChatMessage:
        """Tạo system message (join/leave/etc.)"""
        
        message = ChatMessage(
            group_id=group_id,
            user_id=user_id or 1,  # System user
            content=content,
            message_type=MessageType.SYSTEM
        )
        db.add(message)
        
        group = db.query(ChatGroup).filter(ChatGroup.id == group_id).first()
        if group:
            group.message_count += 1
        
        db.commit()
        db.refresh(message)
        
        return message


class ChatAIService:
    """AI integration for chat"""
    
    @staticmethod
    async def process_message_with_ai(
        db: Session,
        message: ChatMessage
    ) -> Dict[str, Any]:
        """
        Xử lý tin nhắn với AI:
        - Phân loại (question, answer, announcement...)
        - Sentiment analysis
        - Auto-reply nếu được tag @AIBot
        """
        
        # TODO: Integrate with AI Agent system
        
        # Check if AI bot is mentioned
        if message.mentions:
            mentioned_names = [m.get("display", "").lower() for m in message.mentions]
            if any("bot" in name or "ai" in name for name in mentioned_names):
                # AI should reply
                return {
                    "should_reply": True,
                    "prompt": message.content
                }
        
        # Sentiment analysis
        content_lower = message.content.lower()
        if any(word in content_lower for word in ["cảm ơn", "tuyệt", "hay", "👍", "❤️"]):
            sentiment = "positive"
        elif any(word in content_lower for word in ["khó", "không hiểu", "buồn", "😢"]):
            sentiment = "negative"
        else:
            sentiment = "neutral"
        
        message.ai_sentiment = sentiment
        
        # Category classification
        if "?" in message.content or any(word in content_lower for word in ["làm sao", "như thế nào", "tại sao"]):
            message.ai_category = "question"
        elif any(word in content_lower for word in ["thông báo", "notice", "deadline"]):
            message.ai_category = "announcement"
        else:
            message.ai_category = "chitchat"
        
        message.ai_processed = True
        db.commit()
        
        return {
            "sentiment": sentiment,
            "category": message.ai_category,
            "should_reply": False
        }
