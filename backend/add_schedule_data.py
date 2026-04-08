"""
Add schedule data to course sections
"""
from app.database import SessionLocal
from app.models.academic import CourseSection, Term
import random

db = SessionLocal()

current_term = db.query(Term).filter(Term.is_current == True).first()
if not current_term:
    print("No current term!")
    db.close()
    exit(1)

sections = db.query(CourseSection).filter(
    CourseSection.term_id == current_term.id
).all()

print(f"Adding schedule data to {len(sections)} sections...")

rooms = [
    "A101", "A102", "A103", "A104", "A105",
    "B201", "B202", "B203", "B204", "B205",
    "C301", "C302", "C303", "C304", "C305",
    "Lab1", "Lab2", "Lab3", "Lab4", "Lab5"
]

shifts = ["morning", "afternoon", "evening"]

for i, section in enumerate(sections):
    # Assign day of week (0=Monday to 6=Sunday)
    # Distribute across weekdays (0-5)
    section.day_of_week = i % 6
    
    # Assign shift and periods
    shift_idx = i % 3
    section.shift = shifts[shift_idx]
    
    if shift_idx == 0:  # morning
        section.start_period = random.choice([1, 2, 3])
        section.end_period = section.start_period + 2
    elif shift_idx == 1:  # afternoon
        section.start_period = random.choice([6, 7, 8])
        section.end_period = section.start_period + 2
    else:  # evening
        section.start_period = random.choice([10, 11, 12])
        section.end_period = section.start_period + 2
    
    # Assign room
    section.room = random.choice(rooms)
    
    print(f"  ✅ {section.code}: {['T2','T3','T4','T5','T6','T7','CN'][section.day_of_week]}, Tiết {section.start_period}-{section.end_period}, {section.room}")

db.commit()
print(f"\n✅ Updated {len(sections)} sections with schedule data")

db.close()
