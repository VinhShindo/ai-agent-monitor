"""
Social Chat System Models
Group chat như mạng xã hội cho sinh viên
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Enum as SQLEnum, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.database import Base


class GroupType(enum.Enum):
    """Loại group chat"""
    UNIVERSITY = "university"  # Toàn trường
    COHORT = "cohort"  # Theo khóa (K15, K16...)
    CLASS = "class"  # Lớp hành chính
    COURSE = "course"  # Môn học
    CLUB = "club"  # CLB, sở thích
    PROJECT = "project"  # Nhóm dự án
    PRIVATE = "private"  # Chat riêng tư


class GroupVisibility(enum.Enum):
    """Quyền truy cập group"""
    PUBLIC = "public"  # Ai cũng thấy, join tự do
    RESTRICTED = "restricted"  # Ai cũng thấy, cần approve
    PRIVATE = "private"  # Chỉ member thấy, invite only
    SECRET = "secret"  # Hoàn toàn ẩn, invite only


class MemberRole(enum.Enum):
    """Vai trò trong group"""
    OWNER = "owner"  # Người tạo group
    ADMIN = "admin"  # Quản trị viên
    MODERATOR = "moderator"  # Điều hành viên
    MEMBER = "member"  # Thành viên thường
    BOT = "bot"  # AI Bot


class MessageType(enum.Enum):
    """Loại tin nhắn"""
    TEXT = "text"  # Văn bản thường
    IMAGE = "image"  # Hình ảnh
    FILE = "file"  # File đính kèm
    CODE = "code"  # Code snippet
    POLL = "poll"  # Bình chọn
    ANNOUNCEMENT = "announcement"  # Thông báo quan trọng
    SYSTEM = "system"  # Tin nhắn hệ thống


class ChatGroup(Base):
    """
    Group chat - Nhóm trò chuyện
    
    Examples:
    - "DNU General" (university, public)
    - "K15 Community" (cohort, public)
    - "INT1008-01" (class, restricted)
    - "AI Research Club" (club, restricted)
    """
    __tablename__ = "chat_groups"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic info
    name = Column(String(200), nullable=False, index=True)  # "K15 Community"
    slug = Column(String(200), unique=True, index=True)  # "k15-community"
    description = Column(Text)  # Mô tả group
    avatar_url = Column(String(500))  # Avatar group
    cover_url = Column(String(500))  # Cover image
    
    # Classification
    group_type = Column(SQLEnum(GroupType), nullable=False, index=True)
    visibility = Column(SQLEnum(GroupVisibility), default=GroupVisibility.PUBLIC)
    
    # Linking (optional - link to entities)
    cohort_id = Column(Integer, ForeignKey("cohorts.id"))  # Nếu là group khóa
    class_admin_id = Column(Integer, ForeignKey("class_admins.id"))  # Nếu là group lớp
    course_section_id = Column(Integer, ForeignKey("course_sections.id"))  # Nếu là group môn học
    
    # Settings
    is_active = Column(Boolean, default=True)
    allow_guest = Column(Boolean, default=False)  # Cho phép khách vãng lai xem
    require_approval = Column(Boolean, default=False)  # Cần duyệt khi join
    max_members = Column(Integer)  # Giới hạn số thành viên (NULL = không giới hạn)
    
    # Features
    enable_ai_bot = Column(Boolean, default=True)  # Cho phép AI bot tham gia
    enable_reactions = Column(Boolean, default=True)  # Cho phép react tin nhắn
    enable_threads = Column(Boolean, default=True)  # Cho phép thread reply
    enable_polls = Column(Boolean, default=True)  # Cho phép tạo poll
    
    # Metadata
    member_count = Column(Integer, default=0)
    message_count = Column(Integer, default=0)
    tags = Column(JSON)  # ["học tập", "giải trí", "thông báo"]
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_activity_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    members = relationship("ChatGroupMember", back_populates="group", cascade="all, delete-orphan")
    messages = relationship("ChatMessage", back_populates="group", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<ChatGroup {self.name} ({self.group_type.value})>"


class ChatGroupMember(Base):
    """
    Thành viên trong group
    """
    __tablename__ = "chat_group_members"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("chat_groups.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Role & Status
    role = Column(SQLEnum(MemberRole), default=MemberRole.MEMBER, index=True)
    is_muted = Column(Boolean, default=False)  # Tắt thông báo
    is_banned = Column(Boolean, default=False)  # Bị ban khỏi group
    
    # Permissions (for admins/moderators)
    can_post = Column(Boolean, default=True)
    can_delete_messages = Column(Boolean, default=False)
    can_ban_members = Column(Boolean, default=False)
    can_invite = Column(Boolean, default=True)
    
    # Activity tracking
    joined_at = Column(DateTime, default=datetime.utcnow)
    last_read_at = Column(DateTime, default=datetime.utcnow)  # Thời điểm đọc tin nhắn gần nhất
    last_message_at = Column(DateTime)  # Lần gửi tin nhắn gần nhất
    message_count = Column(Integer, default=0)  # Số tin nhắn đã gửi
    
    # Notifications
    unread_count = Column(Integer, default=0)  # Số tin chưa đọc
    mention_count = Column(Integer, default=0)  # Số lần được tag
    
    # Custom settings
    nickname = Column(String(100))  # Biệt danh trong group
    custom_color = Column(String(10))  # Màu hiển thị tên
    
    # Relationships
    group = relationship("ChatGroup", back_populates="members")
    user = relationship("User")
    
    def __repr__(self):
        return f"<ChatGroupMember user={self.user_id} group={self.group_id} role={self.role.value}>"


class ChatMessage(Base):
    """
    Tin nhắn trong group
    """
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("chat_groups.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Message content
    message_type = Column(SQLEnum(MessageType), default=MessageType.TEXT, index=True)
    content = Column(Text, nullable=False)  # Nội dung tin nhắn
    
    # Rich content
    attachments = Column(JSON)  # [{"type": "image", "url": "...", "name": "..."}]
    mentions = Column(JSON)  # [{"user_id": 123, "display": "@john"}]
    links = Column(JSON)  # Preview links
    
    # Threading
    parent_message_id = Column(Integer, ForeignKey("chat_messages.id"))  # Nếu là reply
    thread_count = Column(Integer, default=0)  # Số reply trong thread
    
    # Reactions
    reactions = Column(JSON)  # {"👍": [1, 2, 3], "❤️": [4, 5]}
    reaction_count = Column(Integer, default=0)
    
    # Status
    is_edited = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    is_pinned = Column(Boolean, default=False, index=True)  # Ghim tin nhắn
    is_announcement = Column(Boolean, default=False)  # Thông báo quan trọng
    
    # AI Processing
    ai_processed = Column(Boolean, default=False)  # Đã được AI xử lý chưa
    ai_summary = Column(Text)  # Tóm tắt nội dung (nếu dài)
    ai_sentiment = Column(String(20))  # positive, negative, neutral
    ai_category = Column(String(50))  # question, answer, announcement, chitchat
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    read_by_count = Column(Integer, default=0)  # Số người đã đọc
    
    # Relationships
    group = relationship("ChatGroup", back_populates="messages")
    user = relationship("User")
    parent_message = relationship("ChatMessage", remote_side=[id], backref="replies")
    
    def __repr__(self):
        return f"<ChatMessage id={self.id} group={self.group_id} user={self.user_id}>"


class MessageReaction(Base):
    """
    Reaction cho tin nhắn (emoji)
    """
    __tablename__ = "message_reactions"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("chat_messages.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    emoji = Column(String(10), nullable=False)  # 👍, ❤️, 😂, 🎉...
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Unique constraint: 1 user chỉ react 1 emoji cho 1 message
    __table_args__ = (
        UniqueConstraint('message_id', 'user_id', 'emoji', name='unique_reaction'),
    )


class ChatPoll(Base):
    """
    Poll/Voting trong group chat
    """
    __tablename__ = "chat_polls"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("chat_groups.id"), nullable=False)
    message_id = Column(Integer, ForeignKey("chat_messages.id"), unique=True)
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Poll content
    question = Column(Text, nullable=False)  # "Chọn địa điểm team building?"
    options = Column(JSON, nullable=False)  # [{"id": 1, "text": "Đà Lạt", "votes": 10}]
    
    # Settings
    allow_multiple = Column(Boolean, default=False)  # Cho phép chọn nhiều
    is_anonymous = Column(Boolean, default=False)  # Ẩn danh
    
    # Status
    total_votes = Column(Integer, default=0)
    closes_at = Column(DateTime)  # Thời hạn vote
    is_closed = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ChatInvitation(Base):
    """
    Lời mời vào group (cho RESTRICTED/PRIVATE groups)
    """
    __tablename__ = "chat_invitations"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("chat_groups.id"), nullable=False, index=True)
    inviter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    invitee_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    status = Column(String(20), default="pending")  # pending, accepted, rejected, expired
    message = Column(Text)  # Lời nhắn khi mời
    
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)  # Hết hạn sau 7 ngày
    responded_at = Column(DateTime)
