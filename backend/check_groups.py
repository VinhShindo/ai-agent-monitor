"""
Quick check: List all groups in database
"""
from app.database import SessionLocal
from app.models.social_chat import ChatGroup, ChatGroupMember

db = SessionLocal()

print("\n" + "=" * 70)
print("📋 GROUPS IN DATABASE")
print("=" * 70)

groups = db.query(ChatGroup).order_by(ChatGroup.id).all()

if not groups:
    print("❌ No groups found! Run migration: python migrate_add_social_chat.py")
else:
    print(f"\n✅ Found {len(groups)} groups:\n")
    for g in groups:
        print(f"{g.id:2d}. {g.name:30s} ({g.group_type.value:10s}) "
              f"- {g.member_count:3d} members - Active: {g.is_active}")
        if g.cohort_id:
            print(f"    └─ cohort_id: {g.cohort_id}")

print("\n" + "=" * 70)
print("👥 SAMPLE MEMBERSHIPS")
print("=" * 70)

# Check if any user has memberships
memberships = db.query(ChatGroupMember).limit(10).all()
if memberships:
    print(f"\n✅ Found {db.query(ChatGroupMember).count()} total memberships\n")
    print("Sample memberships:")
    for m in memberships:
        group = db.query(ChatGroup).filter(ChatGroup.id == m.group_id).first()
        print(f"   User {m.user_id} → {group.name if group else 'Unknown'} ({m.role.value})")
else:
    print("⚠️  No memberships yet. Users need to join groups!")

print("\n" + "=" * 70)

db.close()
