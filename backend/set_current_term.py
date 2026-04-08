"""
Set current term to the one with most sections
"""

from app.database import SessionLocal
from app.models.academic import Term, CourseSection
from sqlalchemy import func

db = SessionLocal()

# First, unset all current terms
db.query(Term).update({Term.is_current: False})

# Find term with most sections
term_counts = db.query(
    Term.id,
    Term.code,
    Term.name,
    func.count(CourseSection.id).label('section_count')
).join(CourseSection).group_by(Term.id).order_by(
    func.count(CourseSection.id).desc()
).all()

if term_counts:
    # Set the term with most sections as current
    top_term_id = term_counts[0][0]
    top_term_code = term_counts[0][1]
    top_term_name = term_counts[0][2]
    section_count = term_counts[0][3]
    
    db.query(Term).filter(Term.id == top_term_id).update({Term.is_current: True})
    db.commit()
    
    print(f"Set current term to: {top_term_code} - {top_term_name}")
    print(f"This term has {section_count} sections")
    
    print(f"\nTop 10 terms by section count:")
    for term_id, code, name, count in term_counts[:10]:
        current_marker = " (CURRENT)" if term_id == top_term_id else ""
        print(f"  {code}: {count} sections{current_marker}")
else:
    print("No terms with sections found!")

db.close()
