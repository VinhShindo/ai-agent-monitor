import sys
import os

sys.path.append("/hdd3/speech_project/vietlv/datn/FullDATN/NCKH2026/backend")

from app.database import SessionLocal
from app.models.academic import Course, CourseSection

db = SessionLocal()

courses = [
    Course(code="INT1011", name="Cơ sở toán học cho CNTT", credits=3, theory_periods=30, practice_periods=15),
    Course(code="INT1012", name="Toán rời rạc", credits=3, theory_periods=30, practice_periods=15),
    Course(code="ENG1001", name="Tiếng Anh 1", credits=3, theory_periods=30, practice_periods=15),
    Course(code="SKL1001", name="Kỹ năng mềm", credits=2, theory_periods=30, practice_periods=0),
]

for c in courses:
    if not db.query(Course).filter_by(code=c.code).first():
        db.add(c)
db.commit()

c1 = db.query(Course).filter_by(code="INT1001").first()
c11 = db.query(Course).filter_by(code="INT1011").first()
c12 = db.query(Course).filter_by(code="INT1012").first()
c13 = db.query(Course).filter_by(code="ENG1001").first()
c14 = db.query(Course).filter_by(code="SKL1001").first()

sections = [
    CourseSection(code="INT1001-02", course_id=c1.id if c1 else 1, term_id=2, lecturer_id=1,
                  max_students=50, current_students=0, room="A103",
                  day_of_week=1, start_period=1, end_period=5, shift="morning", status="open"),
    CourseSection(code="INT1011-01", course_id=c11.id if c11 else 11, term_id=2, lecturer_id=2,
                  max_students=50, current_students=0, room="A104",
                  day_of_week=1, start_period=6, end_period=10, shift="afternoon", status="open"),
    CourseSection(code="INT1012-01", course_id=c12.id if c12 else 12, term_id=2, lecturer_id=1,
                  max_students=50, current_students=0, room="A105",
                  day_of_week=2, start_period=1, end_period=5, shift="morning", status="open"),
    CourseSection(code="ENG1001-01", course_id=c13.id if c13 else 13, term_id=2, lecturer_id=2,
                  max_students=50, current_students=0, room="A106",
                  day_of_week=3, start_period=1, end_period=5, shift="morning", status="open"),
    CourseSection(code="SKL1001-01", course_id=c14.id if c14 else 14, term_id=2, lecturer_id=2,
                  max_students=50, current_students=0, room="A107",
                  day_of_week=4, start_period=6, end_period=10, shift="afternoon", status="open"),
]

for s in sections:
    if not db.query(CourseSection).filter_by(code=s.code).first():
        db.add(s)

db.commit()
print("Updated database with courses and sections.")
db.close()
