"""
Enroll ALL students (K16, K17, K18, K19) into course sections
"""
from app.database import SessionLocal
from app.models.academic import CourseSection, Term, Course
from app.models.student import Student, Enrollment

db = SessionLocal()

# Get current term
current_term = db.query(Term).filter(Term.is_current == True).first()
if not current_term:
    print("No current term set!")
    db.close()
    exit(1)

print(f"Current term: {current_term.name}")

# Get all sections in current term
sections = db.query(CourseSection).filter(
    CourseSection.term_id == current_term.id
).all()

print(f"Found {len(sections)} sections in current term")

# Get ALL students
all_students = db.query(Student).all()
print(f"\nTotal students in database: {len(all_students)}")

# Group by cohort
from collections import defaultdict
students_by_cohort = defaultdict(list)
for student in all_students:
    cohort_code = student.cohort.code if student.cohort else 'Unknown'
    students_by_cohort[cohort_code].append(student)

print("\nStudents by cohort:")
for cohort, students in sorted(students_by_cohort.items()):
    print(f"  - {cohort}: {len(students)} students")

# Delete existing enrollments first
print("\nDeleting existing enrollments...")
deleted = db.query(Enrollment).delete()
print(f"Deleted {deleted} existing enrollments")
db.commit()

enrolled_count = 0

# Enroll ALL students into ALL sections
print("\nEnrolling students into sections...")
for section in sections:
    course = db.query(Course).filter(Course.id == section.course_id).first()
    course_code = course.code if course else 'Unknown'
    
    for student in all_students:
        # Create enrollment
        enrollment = Enrollment(
            student_id=student.id,
            section_id=section.id,
            status="enrolled",
            enrolled_by="system"
        )
        db.add(enrollment)
        enrolled_count += 1
    
    # Update current_students count
    section.current_students = len(all_students)
    
    print(f"  ✅ {section.code} ({course_code}): {section.current_students} students")

db.commit()
print(f"\n✅ Total enrollments created: {enrolled_count}")
print(f"✅ Updated student counts for {len(sections)} sections")

db.close()
