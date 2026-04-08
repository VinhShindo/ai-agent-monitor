"""
Check student data - cohort_id
"""
from app.database import SessionLocal
from app.models.student import Student
from app.models.user import User

db = SessionLocal()

print("\n" + "=" * 70)
print("🎓 STUDENTS IN DATABASE")
print("=" * 70)

students = db.query(Student).limit(10).all()

if not students:
    print("❌ No students found!")
else:
    print(f"\n✅ Found {db.query(Student).count()} total students\n")
    print("Sample students (first 10):\n")
    for s in students:
        user = db.query(User).filter(User.id == s.user_id).first()
        name = user.full_name if user else "Unknown"
        cohort_info = f"cohort_id={s.cohort_id}" if s.cohort_id else "NO COHORT"
        print(f"  User {s.user_id:3d}: {name:30s} - {cohort_info}")

print("\n" + "=" * 70)
print("💡 TIP: If students have no cohort_id, update them:")
print("   UPDATE students SET cohort_id = 1 WHERE cohort_id IS NULL;")
print("=" * 70)

db.close()
