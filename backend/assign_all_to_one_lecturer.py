"""
Assign ALL sections to ONE lecturer (super lecturer)
Assign ALL class admins to ONE advisor (super advisor)
"""

from app.database import SessionLocal
from app.models.academic import CourseSection, ClassAdmin
from app.models.lecturer import Lecturer
from app.models.user import User, Role

db = SessionLocal()

# Get lecturer role
lecturer_role = db.query(Role).filter(Role.name == 'lecturer').first()
advisor_role = db.query(Role).filter(Role.name == 'advisor').first()

# Find the default lecturer (gv.default@test.dnu.edu.vn)
super_lecturer_user = db.query(User).filter(User.email == 'gv.default@test.dnu.edu.vn').first()
if super_lecturer_user:
    super_lecturer = db.query(Lecturer).filter(Lecturer.user_id == super_lecturer_user.id).first()
    if super_lecturer:
        # Assign ALL sections to this lecturer
        sections = db.query(CourseSection).all()
        for section in sections:
            section.lecturer_id = super_lecturer.id
        
        db.commit()
        print(f"✓ Assigned ALL {len(sections)} sections to Super Lecturer:")
        print(f"  Email: {super_lecturer_user.email}")
        print(f"  Name: {super_lecturer_user.full_name}")
    else:
        print("✗ Lecturer record not found for gv.default@test.dnu.edu.vn")
else:
    print("✗ User gv.default@test.dnu.edu.vn not found")

print()

# Find the first advisor (cvht.cntt@test.fitdnu.edu.vn)
super_advisor_user = db.query(User).filter(User.email == 'cvht.cntt@test.fitdnu.edu.vn').first()
if super_advisor_user:
    super_advisor = db.query(Lecturer).filter(Lecturer.user_id == super_advisor_user.id).first()
    if super_advisor:
        # Assign ALL class admins to this advisor
        class_admins = db.query(ClassAdmin).all()
        for class_admin in class_admins:
            class_admin.advisor_id = super_advisor.id
        
        db.commit()
        print(f"✓ Assigned ALL {len(class_admins)} class admins to Super Advisor:")
        print(f"  Email: {super_advisor_user.email}")
        print(f"  Name: {super_advisor_user.full_name}")
    else:
        print("✗ Lecturer record not found for cvht.cntt@test.fitdnu.edu.vn")
else:
    print("✗ User cvht.cntt@test.fitdnu.edu.vn not found")

print()
print("="*80)
print("SUMMARY:")
print("="*80)
print(f"Super Lecturer: gv.default@test.dnu.edu.vn")
print(f"  - Can see ALL {db.query(CourseSection).count()} sections")
print(f"  - Can see ALL {db.query(CourseSection).count()} * students enrollments")
print()
print(f"Super Advisor: cvht.cntt@test.fitdnu.edu.vn")
print(f"  - Can see ALL {db.query(ClassAdmin).count()} classes")
print(f"  - Can see ALL {db.query(ClassAdmin).count()} * students")
print("="*80)

db.close()
