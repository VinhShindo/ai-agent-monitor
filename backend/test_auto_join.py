"""
Manually trigger auto-join for test student
"""
from app.database import SessionLocal
from app.models.user import User
from app.services.auto_join_service import auto_join_user_to_groups

db = SessionLocal()

print("\n" + "=" * 70)
print("🧪 TEST: Manual Auto-Join")
print("=" * 70)

# Get a student user (filter by role table)
from app.models.user import Role

student_role = db.query(Role).filter(Role.name == 'student').first()
if not student_role:
    print("❌ No student role found!")
    db.close()
    exit(1)

student_user = db.query(User).filter(
    User.role_id == student_role.id,
    User.id == 36
).first()

if not student_user:
    print("❌ No student user found!")
    db.close()
    exit(1)

print(f"\n👤 Testing with: {student_user.full_name} (ID: {student_user.id})")

# Call auto-join
print("\n🔄 Calling auto_join_user_to_groups...")
try:
    joined_groups = auto_join_user_to_groups(db, student_user)
    
    print(f"\n✅ Successfully joined {len(joined_groups)} groups:")
    for group in joined_groups:
        print(f"   - {group.name} ({group.group_type.value})")
    
    if len(joined_groups) == 0:
        print("⚠️  No new groups joined (may already be member)")

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

# Check current memberships
print("\n📋 Current memberships for this user:")
from app.models.social_chat import ChatGroupMember, ChatGroup

memberships = db.query(ChatGroupMember).filter(
    ChatGroupMember.user_id == student_user.id
).all()

for m in memberships:
    group = db.query(ChatGroup).filter(ChatGroup.id == m.group_id).first()
    print(f"   - {group.name} ({m.role.value})")

print("\n" + "=" * 70)

db.close()
