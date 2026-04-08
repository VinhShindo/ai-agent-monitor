"""
init_social_groups.py - Khởi tạo các groups mặc định cho Social Chat

Usage:
    python init_social_groups.py
"""

from app.database import SessionLocal
from app.services.auto_join_service import ensure_default_groups_exist
from app.models.social_chat import ChatGroup, GroupType, GroupVisibility
from app.models.academic import Cohort

def create_cohort_groups(db):
    """Tạo groups cho các khóa (K16, K17,...)"""
    cohorts = db.query(Cohort).filter(Cohort.is_active == True).all()
    
    print(f"\n📚 Tạo groups cho {len(cohorts)} khóa...")
    
    for cohort in cohorts:
        # Check if cohort group exists
        group_slug = f"{cohort.code.lower()}-tech-hub"
        existing = db.query(ChatGroup).filter(ChatGroup.slug == group_slug).first()
        
        if not existing:
            group = ChatGroup(
                name=f"{cohort.code} Tech Hub",
                slug=group_slug,
                description=f"Cộng đồng sinh viên {cohort.name} - Ngành Công Nghệ Thông Tin",
                group_type=GroupType.COHORT,
                visibility=GroupVisibility.PUBLIC,
                cohort_id=cohort.id,
                enable_ai_bot=True,
                member_count=0,
                message_count=0,
            )
            db.add(group)
            print(f"  ✓ Tạo group: {group.name}")
        else:
            print(f"  - Group đã tồn tại: {existing.name}")
    
    db.commit()


def main():
    print("=" * 70)
    print("🎨 KHỞI TẠO SOCIAL CHAT GROUPS")
    print("=" * 70)
    
    db = SessionLocal()
    
    try:
        # 1. Create default groups
        print("\n🏫 Tạo groups mặc định...")
        ensure_default_groups_exist(db)
        
        # Check created groups
        default_groups = db.query(ChatGroup).filter(
            ChatGroup.group_type == GroupType.UNIVERSITY
        ).all()
        
        print(f"\n✅ Đã có {len(default_groups)} groups mặc định:")
        for g in default_groups:
            print(f"   - {g.name} ({g.slug})")
        
        # 2. Create cohort groups
        create_cohort_groups(db)
        
        # Summary
        total_groups = db.query(ChatGroup).count()
        print(f"\n📊 TỔNG KẾT:")
        print(f"   Tổng số groups: {total_groups}")
        print(f"\n✅ HOÀN TẤT! Bây giờ users có thể truy cập Social Chat.")
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ LỖI: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    main()
