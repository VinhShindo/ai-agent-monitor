"""
Enroll students into course sections based on their grades
"""
from app.database import SessionLocal
from app.models.academic import CourseSection, Term
from app.models.student import Student, Grade, Enrollment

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

enrolled_count = 0

for section in sections:
    # Find students who have grades for this course
    # (meaning they took this course)
    grades = db.query(Grade).filter(
        Grade.course_id == section.course_id
    ).all()
    
    print(f"\nSection {section.code}: Found {len(grades)} students with grades")
    
    for grade in grades:
        # Check if already enrolled
        existing = db.query(Enrollment).filter(
            Enrollment.student_id == grade.student_id,
            Enrollment.section_id == section.id
        ).first()
        
        if not existing:
            # Create enrollment
            enrollment = Enrollment(
                student_id=grade.student_id,
                section_id=section.id,
                status="completed",  # Since they have grades
                midterm_score=grade.midterm_score,
                final_score=grade.final_score,
                total_score=grade.total_score,
                letter_grade=grade.letter_grade,
                grade_4=grade.grade_4
            )
            db.add(enrollment)
            enrolled_count += 1
    
    # Update current_students count
    section.current_students = db.query(Enrollment).filter(
        Enrollment.section_id == section.id
    ).count()

db.commit()
print(f"\n✅ Enrolled {enrolled_count} students into sections")
print(f"✅ Updated student counts for {len(sections)} sections")

db.close()
