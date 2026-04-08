"""
Assign lecturers to course sections randomly for testing
"""

from app.database import SessionLocal
from app.models.academic import CourseSection
from app.models.lecturer import Lecturer
from app.models.user import User, Role
import random

db = SessionLocal()

# Get all lecturers (not advisors)
lecturer_role = db.query(Role).filter(Role.name == 'lecturer').first()
if not lecturer_role:
    print("No lecturer role found!")
    db.close()
    exit(1)

lecturer_users = db.query(User).filter(User.role_id == lecturer_role.id).all()
lecturer_ids = []
for user in lecturer_users:
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == user.id).first()
    if lecturer:
        lecturer_ids.append(lecturer.id)

if not lecturer_ids:
    print("No lecturers found!")
    db.close()
    exit(1)

print(f"Found {len(lecturer_ids)} lecturers: {lecturer_ids}")

# Get all sections without lecturer
sections = db.query(CourseSection).filter(CourseSection.lecturer_id == None).all()
print(f"Found {len(sections)} sections without lecturer")

# Assign random lecturer to each section
assigned = 0
for section in sections:
    section.lecturer_id = random.choice(lecturer_ids)
    assigned += 1

db.commit()
print(f"\n✓ Assigned lecturers to {assigned} sections")

# Verify
sections_with_lecturer = db.query(CourseSection).filter(CourseSection.lecturer_id != None).count()
total_sections = db.query(CourseSection).count()
print(f"✓ Sections with lecturer: {sections_with_lecturer}/{total_sections}")

db.close()
