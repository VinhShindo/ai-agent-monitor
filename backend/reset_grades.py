"""
Reset all grade data (enrollments, grades, terms, sections)
"""

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.student import Enrollment, Grade
from app.models.academic import Term, CourseSection

def reset_grades():
    """Reset all grade-related data"""
    db: Session = SessionLocal()
    
    try:
        # Delete in correct order (foreign key constraints)
        grades_count = db.query(Grade).count()
        db.query(Grade).delete()
        print(f"Deleted {grades_count} grades")
        
        enrollments_count = db.query(Enrollment).count()
        db.query(Enrollment).delete()
        print(f"Deleted {enrollments_count} enrollments")
        
        sections_count = db.query(CourseSection).count()
        db.query(CourseSection).delete()
        print(f"Deleted {sections_count} course sections")
        
        # Only delete terms that start with 'K' (imported terms)
        # Keep the manually created terms (2020-1, 2021-1, etc.)
        terms_count = db.query(Term).filter(Term.code.like('K%')).count()
        db.query(Term).filter(Term.code.like('K%')).delete(synchronize_session=False)
        print(f"Deleted {terms_count} terms (K* only)")
        
        db.commit()
        print("\n✓ All grade data reset successfully")
        
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
        raise
    finally:
        db.close()

if __name__ == '__main__':
    reset_grades()
