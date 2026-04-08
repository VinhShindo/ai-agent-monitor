"""
Check all roles and their data
"""

from app.database import SessionLocal
from app.models.user import User, Role
from app.models.student import Student
from app.models.lecturer import Lecturer
from app.models.academic import CourseSection, ClassAdmin

db = SessionLocal()

print("="*80)
print("CHECKING ALL ROLES")
print("="*80)

# Users by role
print("\nUSERS BY ROLE:")
for role_name in ['admin', 'staff', 'lecturer', 'advisor', 'student']:
    role = db.query(Role).filter(Role.name == role_name).first()
    if role:
        count = db.query(User).filter(User.role_id == role.id).count()
        print(f"  {role_name}: {count}")
    else:
        print(f"  {role_name}: Role not found in database!")

# Students
print("\nSTUDENTS:")
students = db.query(Student).count()
student_role = db.query(Role).filter(Role.name == 'student').first()
student_users = db.query(User).filter(User.role_id == student_role.id).count() if student_role else 0
print(f"  Student records: {students}")
print(f"  Users with student role: {student_users}")

# Lecturers
print("\nLECTURERS:")
lecturers = db.query(Lecturer).count()
lecturer_role = db.query(Role).filter(Role.name == 'lecturer').first()
lecturer_users = db.query(User).filter(User.role_id == lecturer_role.id).count() if lecturer_role else 0
sections_total = db.query(CourseSection).count()
sections_with_lecturer = db.query(CourseSection).filter(CourseSection.lecturer_id != None).count()
print(f"  Lecturer records: {lecturers}")
print(f"  Users with lecturer role: {lecturer_users}")
print(f"  Course sections: {sections_total}")
print(f"  Sections with lecturer assigned: {sections_with_lecturer}")

# Advisors
print("\nADVISORS:")
advisor_role = db.query(Role).filter(Role.name == 'advisor').first()
advisor_users = db.query(User).filter(User.role_id == advisor_role.id).count() if advisor_role else 0
print(f"  Users with advisor role: {advisor_users}")

# Class Admins
print("\nCLASS ADMINS:")
class_admins = db.query(ClassAdmin).count()
class_admins_with_advisor = db.query(ClassAdmin).filter(ClassAdmin.advisor_id != None).count()
print(f"  Class admin records: {class_admins}")
print(f"  Class admins with advisor: {class_admins_with_advisor}")

# Check if lecturers have user accounts
print("\n" + "="*80)
print("CHECKING LECTURER-USER LINKAGE:")
print("="*80)
lecturers_all = db.query(Lecturer).limit(5).all()
for lec in lecturers_all:
    user = db.query(User).filter(User.id == lec.user_id).first()
    if user:
        print(f"  Lecturer ID {lec.id}: User {user.email} (role: {user.role})")
    else:
        print(f"  Lecturer ID {lec.id}: NO USER FOUND!")

# Check sections
print("\n" + "="*80)
print("SAMPLE COURSE SECTIONS:")
print("="*80)
sections = db.query(CourseSection).limit(5).all()
for section in sections:
    lecturer_info = "No lecturer"
    if section.lecturer_id:
        lec = db.query(Lecturer).filter(Lecturer.id == section.lecturer_id).first()
        if lec:
            user = db.query(User).filter(User.id == lec.user_id).first()
            lecturer_info = f"Lecturer: {user.full_name if user else 'Unknown'}"
    print(f"  Section {section.code}: {lecturer_info}")

db.close()
