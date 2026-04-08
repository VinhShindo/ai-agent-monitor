from app.database import SessionLocal
from app.models.student import Grade, Enrollment
from app.models.academic import Term, CourseSection

db = SessionLocal()
print(f'Enrollments: {db.query(Enrollment).count()}')
print(f'Grades: {db.query(Grade).count()}')
print(f'Terms (K*): {db.query(Term).filter(Term.code.startswith("K")).count()}')
print(f'Sections: {db.query(CourseSection).count()}')
db.close()
