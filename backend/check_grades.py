"""
Script kiểm tra dữ liệu điểm đã import
"""

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.student import Student, Enrollment, Grade
from app.models.academic import Course, Term, CourseSection
import json

def check_grades():
    """Kiểm tra dữ liệu điểm"""
    db: Session = SessionLocal()
    
    try:
        # Thống kê tổng quan
        total_students = db.query(Student).count()
        total_enrollments = db.query(Enrollment).count()
        total_grades = db.query(Grade).count()
        total_terms = db.query(Term).count()
        total_sections = db.query(CourseSection).count()
        
        print("=" * 80)
        print("THỐNG KÊ TỔNG QUAN")
        print("=" * 80)
        print(f"Tổng số sinh viên: {total_students}")
        print(f"Tổng số đăng ký môn học (enrollments): {total_enrollments}")
        print(f"Tổng số bản ghi điểm (grades): {total_grades}")
        print(f"Tổng số học kỳ (terms): {total_terms}")
        print(f"Tổng số lớp học phần (sections): {total_sections}")
        print()
        
        # Thống kê theo học kỳ
        print("=" * 80)
        print("THỐNG KÊ THEO HỌC KỲ")
        print("=" * 80)
        terms = db.query(Term).order_by(Term.code).all()
        for term in terms:
            enrollments_count = db.query(Enrollment).join(CourseSection).filter(
                CourseSection.term_id == term.id
            ).count()
            sections_count = db.query(CourseSection).filter(
                CourseSection.term_id == term.id
            ).count()
            print(f"{term.code:15} | Enrollments: {enrollments_count:5} | Sections: {sections_count:3}")
        print()
        
        # Thống kê sinh viên có nhiều môn nhất
        print("=" * 80)
        print("TOP 10 SINH VIÊN CÓ NHIỀU MÔN HỌC NHẤT")
        print("=" * 80)
        from sqlalchemy import func
        top_students = db.query(
            Student.student_code,
            Student.user_id,
            func.count(Enrollment.id).label('enrollment_count')
        ).join(Enrollment).group_by(Student.id).order_by(
            func.count(Enrollment.id).desc()
        ).limit(10).all()
        
        for student_code, user_id, count in top_students:
            # Get student name from user
            from app.models.user import User
            user = db.query(User).filter(User.id == user_id).first()
            name = user.full_name if user else "N/A"
            print(f"{student_code:15} | {name:30} | {count:3} môn")
        print()
        
        # Thống kê điểm
        print("=" * 80)
        print("THỐNG KÊ ĐIỂM")
        print("=" * 80)
        grades_with_score = db.query(Grade).filter(Grade.total_score_10.isnot(None)).all()
        if grades_with_score:
            avg_score = sum(g.total_score_10 for g in grades_with_score) / len(grades_with_score)
            passed_count = db.query(Grade).filter(Grade.is_passed == True).count()
            failed_count = db.query(Grade).filter(Grade.is_passed == False).count()
            
            print(f"Điểm trung bình (hệ 10): {avg_score:.2f}")
            print(f"Số môn đạt: {passed_count}")
            print(f"Số môn không đạt: {failed_count}")
            print(f"Tỷ lệ đạt: {passed_count/(passed_count+failed_count)*100:.1f}%")
        print()
        
        # Phân bố điểm chữ
        print("=" * 80)
        print("PHÂN BỐ ĐIỂM CHỮ")
        print("=" * 80)
        letter_grades = db.query(
            Grade.letter_grade,
            func.count(Grade.id).label('count')
        ).filter(Grade.letter_grade.isnot(None)).group_by(
            Grade.letter_grade
        ).order_by(Grade.letter_grade).all()
        
        for letter, count in letter_grades:
            print(f"{letter:5} | {count:5} môn")
        print()
        
        # Sample: Xem điểm của 1 sinh viên
        print("=" * 80)
        print("MẪU: ĐIỂM CỦA 1 SINH VIÊN")
        print("=" * 80)
        sample_student = db.query(Student).join(Enrollment).first()
        if sample_student:
            print(f"Sinh viên: {sample_student.student_code}")
            enrollments = db.query(Enrollment).filter(
                Enrollment.student_id == sample_student.id
            ).join(CourseSection).join(Course).join(Term).limit(10).all()
            
            for enrollment in enrollments:
                section = enrollment.section
                course = section.course
                term = section.term
                grade = enrollment.grade
                
                score_str = f"{grade.total_score_10:.1f}" if grade and grade.total_score_10 else "N/A"
                letter_str = grade.letter_grade if grade and grade.letter_grade else "N/A"
                
                print(f"  {term.code:10} | {course.code:10} | {course.name:40} | {score_str:5} | {letter_str}")
        
        print("=" * 80)
        
    finally:
        db.close()

if __name__ == '__main__':
    check_grades()
