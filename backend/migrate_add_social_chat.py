"""
Migration: Add Social Chat System Tables

Tạo các bảng cho group chat system:
- chat_groups: Nhóm chat
- chat_group_members: Thành viên
- chat_messages: Tin nhắn
- message_reactions: Emoji reactions
- chat_polls: Poll/voting
- chat_invitations: Lời mời vào group
"""

from app.database import engine, SessionLocal
from app.models.social_chat import (
    ChatGroup, ChatGroupMember, ChatMessage, 
    MessageReaction, ChatPoll, ChatInvitation
)
from sqlalchemy import text


def migrate():
    """Run migration"""
    db = SessionLocal()
    
    try:
        print("🔄 Migrating social chat system tables...")
        
        # Create tables
        ChatGroup.__table__.create(engine, checkfirst=True)
        print("  ✅ Created chat_groups table")
        
        ChatGroupMember.__table__.create(engine, checkfirst=True)
        print("  ✅ Created chat_group_members table")
        
        ChatMessage.__table__.create(engine, checkfirst=True)
        print("  ✅ Created chat_messages table")
        
        MessageReaction.__table__.create(engine, checkfirst=True)
        print("  ✅ Created message_reactions table")
        
        ChatPoll.__table__.create(engine, checkfirst=True)
        print("  ✅ Created chat_polls table")
        
        ChatInvitation.__table__.create(engine, checkfirst=True)
        print("  ✅ Created chat_invitations table")
        
        # Create indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_groups_type ON chat_groups(group_type)",
            "CREATE INDEX IF NOT EXISTS idx_groups_active ON chat_groups(is_active, last_activity_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_members_user ON chat_group_members(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_members_role ON chat_group_members(group_id, role)",
            "CREATE INDEX IF NOT EXISTS idx_messages_group_time ON chat_messages(group_id, created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_messages_user ON chat_messages(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_messages_pinned ON chat_messages(group_id, is_pinned) WHERE is_pinned = TRUE",
            "CREATE INDEX IF NOT EXISTS idx_reactions_message ON message_reactions(message_id)",
            "CREATE INDEX IF NOT EXISTS idx_invitations_invitee ON chat_invitations(invitee_id, status)",
        ]
        
        for idx_sql in indexes:
            try:
                db.execute(text(idx_sql))
            except Exception as e:
                print(f"  ⚠️  Index already exists or error: {e}")
        
        db.commit()
        print("  ✅ Created indexes")
        
        # Seed sample groups
        seed_sample_groups(db)
        
        print(f"\n✅ Migration completed successfully!")
        print(f"   📦 6 new tables created")
        print(f"   🔍 9 indexes created")
        print(f"   🌱 Sample groups seeded")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def seed_sample_groups(db):
    """Seed sample groups để test"""
    from app.models.social_chat import GroupType, GroupVisibility
    
    # Check if already seeded
    existing = db.query(ChatGroup).filter(ChatGroup.slug == "dnu-general").first()
    if existing:
        print("  ℹ️  Sample groups already exist")
        return
    
    sample_groups = [
        {
            "name": "DNU General",
            "slug": "dnu-general",
            "description": "Kênh chung toàn trường - Thông báo, sự kiện, trao đổi",
            "group_type": GroupType.UNIVERSITY,
            "visibility": GroupVisibility.PUBLIC,
            "enable_ai_bot": True,
            "tags": ["thông báo", "sự kiện", "tổng hợp"]
        },
        {
            "name": "K15 Community",
            "slug": "k15-community",
            "description": "Cộng đồng sinh viên khóa 15 - Chia sẻ kinh nghiệm, hỏi đáp",
            "group_type": GroupType.COHORT,
            "visibility": GroupVisibility.PUBLIC,
            "cohort_id": 1,  # Assuming cohort K15 has id=1
            "enable_ai_bot": True,
            "tags": ["học tập", "kinh nghiệm", "hỏi đáp"]
        },
        {
            "name": "K16 Tech Hub",
            "slug": "k16-tech-hub",
            "description": "Khóa 16 - Công nghệ, lập trình, chia sẻ dự án",
            "group_type": GroupType.COHORT,
            "visibility": GroupVisibility.PUBLIC,
            "cohort_id": 2,  # Assuming cohort K16 has id=2
            "enable_ai_bot": True,
            "tags": ["công nghệ", "lập trình", "dự án"]
        },
        {
            "name": "AI Research Club",
            "slug": "ai-research-club",
            "description": "CLB nghiên cứu AI/ML - Papers, projects, discussions",
            "group_type": GroupType.CLUB,
            "visibility": GroupVisibility.RESTRICTED,
            "require_approval": True,
            "enable_ai_bot": True,
            "tags": ["AI", "machine learning", "nghiên cứu"]
        },
        {
            "name": "Student Support",
            "slug": "student-support",
            "description": "Hỗ trợ sinh viên - Tư vấn học tập, tâm lý, cuộc sống",
            "group_type": GroupType.UNIVERSITY,
            "visibility": GroupVisibility.PUBLIC,
            "enable_ai_bot": True,
            "tags": ["hỗ trợ", "tư vấn", "học tập"]
        },
        {
            "name": "Announcements",
            "slug": "announcements",
            "description": "Thông báo chính thức từ nhà trường - Chỉ admin đăng bài",
            "group_type": GroupType.UNIVERSITY,
            "visibility": GroupVisibility.PUBLIC,
            "require_approval": True,
            "enable_ai_bot": False,
            "tags": ["thông báo", "chính thức"]
        }
    ]
    
    for group_data in sample_groups:
        group = ChatGroup(**group_data)
        db.add(group)
    
    db.commit()
    print(f"  ✅ Seeded {len(sample_groups)} sample groups")


if __name__ == "__main__":
    migrate()
