import sys
import os

sys.path.append("/hdd3/speech_project/vietlv/datn/FullDATN/NCKH2026/backend")

from app.database import SessionLocal
from app.models.academic import CourseSection, Term

db = SessionLocal()

# Find the current term
current_term = db.query(Term).filter(Term.is_current == True).first()
if current_term:
    term_id = current_term.id
    
    sections = db.query(CourseSection).filter(CourseSection.code.in_([
        'INT1001-02', 'INT1011-01', 'INT1012-01', 'ENG1001-01', 'SKL1001-01'
    ])).all()
    
    for s in sections:
        s.term_id = term_id
        print(f"Updated {s.code} to term_id = {term_id}")
    
    db.commit()
    print("Done solving!")
    
db.close()
