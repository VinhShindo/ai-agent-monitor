"""
Test lecturer API to see if they can see sections now
"""

from app.database import SessionLocal
from app.models.lecturer import Lecturer
from app.models.academic import CourseSection, Term
from app.models.user import User, Role
from app.models.student import Enrollment

db = SessionLocal()

# Get current term
current_term = db.query(Term).filter(Term.is_current == True).first()
print(f"Current term: {current_term.code if current_term else 'None'}")

# Get all lecturers
lecturer_role = db.query(Role).filter(Role.name == 'lecturer').first()
lecturer_users = db.query(User).filter(User.role_id == lecturer_role.id).all()

print(f"\n{'='*80}")
print("TESTING LECTURER API LOGIC")
print(f"{'='*80}")

for user in lecturer_users:
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == user.id).first()
    if not lecturer:
        continue
    
    # Simulate API query
    query = db.query(CourseSection).filter(CourseSection.lecturer_id == lecturer.id)
    
    # Filter by current term (like the API does)
    if current_term:
        query = query.filter(CourseSection.term_id == current_term.id)
    
    sections = query.all()
    
    # Count students
    total_students = 0
    for section in sections:
        enrollments = db.query(Enrollment).filter(
            Enrollment.section_id == section.id,
            Enrollment.status == "completed"  # Note: API uses "enrolled" but our data has "completed"
        ).count()
        total_students += enrollments
    
    print(f"\n{user.full_name} ({user.email})")
    print(f"  Sections in current term: {len(sections)}")
    print(f"  Total students: {total_students}")
    
    if sections:
        print(f"  Sample sections:")
        for section in sections[:3]:
            enrollments = db.query(Enrollment).filter(
                Enrollment.section_id == section.id
            ).count()
            print(f"    - {section.code}: {enrollments} students")

db.close()
