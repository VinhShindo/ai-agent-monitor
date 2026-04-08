"""
Verify that lecturers can see their students
"""

from app.database import SessionLocal
from app.models.lecturer import Lecturer
from app.models.academic import CourseSection
from app.models.student import Enrollment, Student
from app.models.user import User, Role

db = SessionLocal()

# Get all lecturers
lecturer_role = db.query(Role).filter(Role.name == 'lecturer').first()
lecturer_users = db.query(User).filter(User.role_id == lecturer_role.id).all()

print("="*80)
print("LECTURER -> SECTIONS -> STUDENTS VERIFICATION")
print("="*80)

for user in lecturer_users:
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == user.id).first()
    if not lecturer:
        continue
    
    # Get sections taught by this lecturer
    sections = db.query(CourseSection).filter(CourseSection.lecturer_id == lecturer.id).all()
    
    # Count total students
    total_students = 0
    for section in sections:
        enrollments = db.query(Enrollment).filter(Enrollment.section_id == section.id).count()
        total_students += enrollments
    
    print(f"\n{user.full_name} ({user.email})")
    print(f"  Sections: {len(sections)}")
    print(f"  Total students: {total_students}")
    
    # Show first 3 sections
    if sections:
        print(f"  Sample sections:")
        for section in sections[:3]:
            enrollments = db.query(Enrollment).filter(Enrollment.section_id == section.id).count()
            print(f"    - {section.code}: {enrollments} students")

# Check advisors
print("\n" + "="*80)
print("ADVISOR -> CLASS ADMINS -> STUDENTS VERIFICATION")
print("="*80)

advisor_role = db.query(Role).filter(Role.name == 'advisor').first()
advisor_users = db.query(User).filter(User.role_id == advisor_role.id).all()

from app.models.academic import ClassAdmin

for user in advisor_users:
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == user.id).first()
    if not lecturer:
        continue
    
    # Get class admins advised by this advisor
    class_admins = db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()
    
    # Count total students
    total_students = 0
    for class_admin in class_admins:
        students = db.query(Student).filter(Student.class_admin_id == class_admin.id).count()
        total_students += students
    
    print(f"\n{user.full_name} ({user.email})")
    print(f"  Class admins: {len(class_admins)}")
    print(f"  Total students: {total_students}")
    
    # Show first 3 classes
    if class_admins:
        print(f"  Sample classes:")
        for class_admin in class_admins[:3]:
            students = db.query(Student).filter(Student.class_admin_id == class_admin.id).count()
            print(f"    - {class_admin.code}: {students} students")

print("\n" + "="*80)

db.close()
