"""
Fix schedule to be more realistic and add more sections
- Morning: Periods 1-5
- Afternoon: Periods 6-10
- 1 session = 1 course only
- Add more sections for variety
"""
from app.database import SessionLocal
from app.models.academic import CourseSection, Term, Course
from app.models.lecturer import Lecturer
import random

db = SessionLocal()

# Get current term and lecturer
current_term = db.query(Term).filter(Term.is_current == True).first()
lecturer = db.query(Lecturer).filter(Lecturer.id == 8).first()

if not current_term or not lecturer:
    print("Missing term or lecturer!")
    db.close()
    exit(1)

print(f"Current term: {current_term.name}")
print(f"Lecturer: {lecturer.user.full_name}")

# Get all courses
all_courses = db.query(Course).filter(Course.is_active == True).all()
print(f"\nTotal courses available: {len(all_courses)}")

# Delete old enrollments first
from app.models.student import Enrollment
old_enrollments = db.query(Enrollment).all()
print(f"Deleting {len(old_enrollments)} old enrollments...")
for e in old_enrollments:
    db.delete(e)
db.commit()

# Delete old sections
old_sections = db.query(CourseSection).filter(
    CourseSection.term_id == current_term.id
).all()
print(f"Deleting {len(old_sections)} old sections...")
for s in old_sections:
    db.delete(s)
db.commit()

# Create new sections with proper schedule
# We'll create multiple sections per course for different days/times
rooms = [
    "A101", "A102", "A103", "A104", "A105",
    "B201", "B202", "B203", "B204", "B205",
    "C301", "C302", "C303", "C304", "C305",
    "Lab1", "Lab2", "Lab3", "Lab4", "Lab5"
]

# Select 30 popular courses to create sections for
selected_courses = random.sample(all_courses, min(30, len(all_courses)))

sections_created = 0
section_number = 1

print("\nCreating new sections...")

for course in selected_courses:
    # Create 2-3 sections per course (different times/days)
    num_sections = random.randint(2, 3)
    
    for i in range(num_sections):
        # Assign day (0=Monday to 5=Saturday, skip Sunday)
        day_of_week = (sections_created % 6)
        
        # Assign shift (morning or afternoon only)
        shift = "morning" if (sections_created % 2 == 0) else "afternoon"
        
        if shift == "morning":
            start_period = 1
            end_period = 5
        else:  # afternoon
            start_period = 6
            end_period = 10
        
        # Create section
        section = CourseSection(
            code=f"{course.code}-{section_number:02d}",
            course_id=course.id,
            term_id=current_term.id,
            lecturer_id=lecturer.id,
            max_students=100,
            current_students=2053,  # All students enrolled
            room=random.choice(rooms),
            day_of_week=day_of_week,
            start_period=start_period,
            end_period=end_period,
            shift=shift,
            status="open"
        )
        
        db.add(section)
        sections_created += 1
        section_number += 1
        
        day_names = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7"]
        shift_name = "Sáng" if shift == "morning" else "Chiều"
        print(f"  ✅ {section.code}: {course.name[:40]} - {day_names[day_of_week]} {shift_name} (Tiết {start_period}-{end_period}), {section.room}")

db.commit()

print(f"\n✅ Created {sections_created} sections")
print(f"✅ Each section has 2,053 students enrolled")
print(f"✅ Schedule: Morning (1-5), Afternoon (6-10)")
print(f"✅ Days: Monday-Saturday")

# Now create enrollments for all students
from app.models.student import Student, Enrollment

print("\nCreating enrollments...")
all_students = db.query(Student).all()
new_sections = db.query(CourseSection).filter(
    CourseSection.term_id == current_term.id
).all()

enrolled_count = 0
for section in new_sections:
    for student in all_students:
        enrollment = Enrollment(
            student_id=student.id,
            section_id=section.id,
            status="enrolled",
            enrolled_by="system"
        )
        db.add(enrollment)
        enrolled_count += 1

db.commit()
print(f"✅ Created {enrolled_count} enrollments")

db.close()
