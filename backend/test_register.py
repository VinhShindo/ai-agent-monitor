import sys
import logging
sys.path.append("/hdd3/speech_project/vietlv/datn/FullDATN/NCKH2026/backend")
from app.database import SessionLocal
from app.models.student import Student, Enrollment, Grade
from app.models.academic import CourseSection, Term, Course
from sqlalchemy.orm import Session
from fastapi import HTTPException

db = SessionLocal()
student = db.query(Student).filter(Student.user_id == 5).first()
section = db.query(CourseSection).filter(CourseSection.code == "INT1011-01").first()
current_term = db.query(Term).filter(Term.is_current == True).first()

try:
    if not section: raise Exception("Không tìm thấy lớp học phần")
    if section.status != "open": raise Exception("Lớp học phần không mở đăng ký")
    if section.current_students >= section.max_students: raise Exception("Lớp học phần đã đầy")
    
    existing = db.query(Enrollment).filter(Enrollment.student_id == student.id, Enrollment.section_id == section.id).first()
    if existing: raise Exception("Đã đăng ký học phần này")
    
    same_course = db.query(Enrollment).join(CourseSection).filter(
        Enrollment.student_id == student.id,
        CourseSection.course_id == section.course_id,
        CourseSection.term_id == current_term.id,
        Enrollment.status == "enrolled"
    ).first()
    if same_course: raise Exception("Đã đăng ký môn học này trong học kỳ hiện tại")
    
    course = section.course
    if course:
        prereq_ids = {p.prerequisite_id for p in course.prerequisites}
        if prereq_ids:
            passed_grades = db.query(Grade).filter(Grade.student_id == student.id, Grade.is_passed == True).all()
            passed_course_ids = set()
            for g in passed_grades:
                if g.enrollment and g.enrollment.section:
                    passed_course_ids.add(g.enrollment.section.course_id)
            missing = prereq_ids - passed_course_ids
            if missing:
                missing_names = db.query(Course).filter(Course.id.in_(missing)).all()
                names = ", ".join(c.name for c in missing_names)
                raise Exception(f"Chưa học môn tiên quyết: {names}")
            
    MAX_CREDITS = 300
    if current_term and course:
        enrolled_credits = sum(e.section.course.credits for e in db.query(Enrollment).join(CourseSection).filter(Enrollment.student_id == student.id, CourseSection.term_id == current_term.id, Enrollment.status == "enrolled").all() if e.section and e.section.course)
        print(f"Enrolled credits: {enrolled_credits}")
        print(f"Course credits: {course.credits}")
        if enrolled_credits + course.credits > MAX_CREDITS:
            raise Exception("Vượt tín chỉ")
            
    print("ALL CHECKS PASSED")
except Exception as e:
    print(f"ERROR: {e}")

db.close()
