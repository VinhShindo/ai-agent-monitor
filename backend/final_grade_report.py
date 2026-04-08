"""
Final grade import report
"""

from app.database import SessionLocal
from app.models.student import Student, Grade, Enrollment
from app.models.academic import Course, Term, CourseSection
from sqlalchemy import func
import json

db = SessionLocal()

# Basic stats
total_students = db.query(Student).count()
total_enrollments = db.query(Enrollment).count()
total_grades = db.query(Grade).count()
total_terms = db.query(Term).filter(Term.code.startswith('K')).count()
total_sections = db.query(CourseSection).count()
total_courses = db.query(Course).count()

print("="*80)
print("FINAL GRADE IMPORT REPORT")
print("="*80)
print(f"Total students: {total_students}")
print(f"Total courses in database: {total_courses}")
print(f"Total enrollments: {total_enrollments}")
print(f"Total grade records: {total_grades}")
print(f"Total terms (K*): {total_terms}")
print(f"Total course sections: {total_sections}")
print(f"\nAverage enrollments per student: {total_enrollments/total_students:.1f}")

# Grade statistics
grades_with_score = db.query(Grade).filter(Grade.total_score_10.isnot(None)).all()
if grades_with_score:
    avg_score = sum(g.total_score_10 for g in grades_with_score) / len(grades_with_score)
    passed_count = db.query(Grade).filter(Grade.is_passed == True).count()
    failed_count = db.query(Grade).filter(Grade.is_passed == False).count()
    
    print(f"\nAverage score (10-point scale): {avg_score:.2f}")
    print(f"Passed courses: {passed_count} ({passed_count/(passed_count+failed_count)*100:.1f}%)")
    print(f"Failed courses: {failed_count} ({failed_count/(passed_count+failed_count)*100:.1f}%)")

# Top students by number of courses
print(f"\n{'='*80}")
print("TOP 5 STUDENTS BY NUMBER OF COURSES")
print(f"{'='*80}")
from app.models.user import User
top_students = db.query(
    Student.student_code,
    Student.user_id,
    func.count(Enrollment.id).label('count')
).join(Enrollment).group_by(Student.id).order_by(
    func.count(Enrollment.id).desc()
).limit(5).all()

for student_code, user_id, count in top_students:
    user = db.query(User).filter(User.id == user_id).first()
    name = user.full_name if user else "N/A"
    print(f"{student_code} - {name}: {count} courses")

# Terms breakdown
print(f"\n{'='*80}")
print("ENROLLMENTS BY TERM")
print(f"{'='*80}")
terms = db.query(Term).filter(Term.code.startswith('K')).order_by(Term.code).all()
for term in terms:
    count = db.query(Enrollment).join(CourseSection).filter(
        CourseSection.term_id == term.id
    ).count()
    print(f"{term.code}: {count} enrollments")

# Export summary to JSON
summary = {
    'total_students': total_students,
    'total_courses': total_courses,
    'total_enrollments': total_enrollments,
    'total_grades': total_grades,
    'total_terms': total_terms,
    'total_sections': total_sections,
    'avg_enrollments_per_student': round(total_enrollments/total_students, 1),
    'avg_score_10': round(avg_score, 2) if grades_with_score else 0,
    'passed_count': passed_count if grades_with_score else 0,
    'failed_count': failed_count if grades_with_score else 0,
    'pass_rate': round(passed_count/(passed_count+failed_count)*100, 1) if grades_with_score else 0
}

with open('grade_import_summary.json', 'w', encoding='utf-8') as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print(f"\n{'='*80}")
print("Summary exported to grade_import_summary.json")
print(f"{'='*80}")

db.close()
