"""
Script to create 2025-2026 term with course sections for student registration
"""
from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models.academic import Term, CourseSection
from sqlalchemy import text

db = SessionLocal()

try:
    # Check if Term 2025-1 exists
    term_2025_1 = db.query(Term).filter(Term.code == "2025-1").first()
    
    if not term_2025_1:
        # Create Term 2025-2026 Semester 1
        term_2025_1 = Term(
            code="2025-1",
            name="Học kỳ 1 năm học 2025-2026",
            academic_year="2025-2026",
            semester=1,
            start_date=datetime(2025, 9, 1),
            end_date=datetime(2025, 12, 31),
            registration_start=datetime(2025, 8, 1),
            registration_end=datetime(2025, 8, 20),
        )
        db.add(term_2025_1)
        db.flush()
        print(f"✓ Created term: {term_2025_1.code} (ID: {term_2025_1.id})")
    else:
        print(f"✓ Using existing term: {term_2025_1.code} (ID: {term_2025_1.id})")
    
    # Get lecturers for assignment
    lecturers = db.execute(text("SELECT id FROM lecturers LIMIT 5")).fetchall()
    lecturer_ids = [l[0] for l in lecturers]
    
    if not lecturer_ids:
        print("⚠ No lecturers found, sections will have no instructor")
        lecturer_ids = [None]
    
    # Courses that student 1 needs to register
    # Based on gap analysis: INT1008, INT1009, INT1025, INT1034, INT1028, INT1027, INT1026
    courses_to_add = [
        (8, 'INT1008', 'Trí tuệ nhân tạo'),
        (9, 'INT1009', 'Machine Learning'),
        (23, 'INT1025', 'Khai phá dữ liệu'),
        (31, 'INT1034', 'Bảo mật ứng dụng Web'),
        (26, 'INT1028', 'Xử lý ngôn ngữ tự nhiên'),
        (25, 'INT1027', 'Thị giác máy tính'),
        (24, 'INT1026', 'Học sâu (Deep Learning)'),
    ]
    
    # Schedule templates - different time slots
    schedules = [
        {'day': 2, 'start': 1, 'end': 3, 'shift': 'morning', 'room': 'B201'},   # Monday 7:00-9:15
        {'day': 2, 'start': 4, 'end': 6, 'shift': 'afternoon', 'room': 'B202'}, # Monday 13:00-15:15
        {'day': 3, 'start': 1, 'end': 3, 'shift': 'morning', 'room': 'B203'},   # Tuesday 7:00-9:15
        {'day': 3, 'start': 4, 'end': 6, 'shift': 'afternoon', 'room': 'B204'}, # Tuesday 13:00-15:15
        {'day': 4, 'start': 1, 'end': 3, 'shift': 'morning', 'room': 'B205'},   # Wednesday 7:00-9:15
        {'day': 4, 'start': 4, 'end': 6, 'shift': 'afternoon', 'room': 'B206'}, # Wednesday 13:00-15:15
        {'day': 5, 'start': 1, 'end': 3, 'shift': 'morning', 'room': 'B207'},   # Thursday 7:00-9:15
    ]
    
    sections_created = 0
    
    for idx, (course_id, course_code, course_name) in enumerate(courses_to_add):
        # Create 2 sections per course for variety
        for section_num in range(1, 3):
            schedule = schedules[(idx * 2 + section_num - 1) % len(schedules)]
            lecturer_id = lecturer_ids[(idx * 2 + section_num - 1) % len(lecturer_ids)]
            
            section = CourseSection(
                code=f"{course_code}-2025-T0{section_num}",
                course_id=course_id,
                term_id=term_2025_1.id,
                lecturer_id=lecturer_id,
                max_students=50,
                current_students=0,
                room=schedule['room'],
                day_of_week=schedule['day'],
                start_period=schedule['start'],
                end_period=schedule['end'],
                shift=schedule['shift'],
                status='open'
            )
            db.add(section)
            sections_created += 1
            
            print(f"  ✓ Created section: {section.code} - {course_name} ({schedule['room']}, {schedule['shift']})")
    
    db.commit()
    print(f"\n✅ Successfully created term and {sections_created} course sections!")
    print(f"\nTerm ID: {term_2025_1.id}")
    print(f"Term Code: {term_2025_1.code}")
    print(f"Use this term_id in frontend to generate registration options.")
    
except Exception as e:
    db.rollback()
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    db.close()
