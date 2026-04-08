"""
Enroll students into course sections based on their class
For current term (K17-0), enroll all K17 students
"""
from app.database import SessionLocal
from app.models.academic import CourseSection, Term, ClassAdmin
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

# Get all K17 students (since current term is K17-0)
k17_classes = db.query(ClassAdmin).filter(
    ClassAdmin.code.like('D17%')
).all()

print(f"Found {len(k17_classes)} K17 classes")

all_k17_students = []
for cls in k17_classes:
    students = db.query(Student).filter(Student.class_admin_id == cls.id).all()
    all_k17_students.extend(students)
    print(f"  - {cls.code}: {len(students)} students")

print(f"\nTotal K17 students: {len(all_k17_students)}")

enrolled_count = 0

# Enroll all K17 students into all sections
for section in sections:
    print(f"\nEnrolling students into {section.code}...")
    
    for student in all_k17_students:
        # Check if already enrolled
        existing = db.query(Enrollment).filter(
            Enrollment.student_id == student.id,
            Enrollment.section_id == section.id
        ).first()
        
        if not existing:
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
    section.current_students = db.query(Enrollment).filter(
        Enrollment.section_id == section.id
    ).count()
    
    print(f"  ✅ {section.code}: {section.current_students} students enrolled")

db.commit()
print(f"\n✅ Total enrollments created: {enrolled_count}")
print(f"✅ Updated student counts for {len(sections)} sections")

db.close()
