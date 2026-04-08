"""
Export mẫu điểm của một số sinh viên ra JSON để xem
"""

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.student import Student, Enrollment, Grade
from app.models.academic import Course, Term, CourseSection
from app.models.user import User
import json

def export_sample_grades():
    """Export mẫu điểm của 3 sinh viên"""
    db: Session = SessionLocal()
    
    try:
        # Lấy 3 sinh viên có nhiều môn nhất
        from sqlalchemy import func
        top_students = db.query(Student).join(Enrollment).group_by(
            Student.id
        ).order_by(func.count(Enrollment.id).desc()).limit(3).all()
        
        result = []
        
        for student in top_students:
            user = db.query(User).filter(User.id == student.user_id).first()
            
            student_data = {
                'student_code': student.student_code,
                'full_name': user.full_name if user else 'N/A',
                'gpa_10': student.gpa_10,
                'gpa_4': student.gpa_4,
                'total_credits': student.total_credits_earned,
                'grades': []
            }
            
            # Lấy tất cả điểm của sinh viên
            enrollments = db.query(Enrollment).filter(
                Enrollment.student_id == student.id
            ).join(CourseSection).join(Course).join(Term).order_by(
                Term.code, Course.code
            ).all()
            
            for enrollment in enrollments:
                section = enrollment.section
                course = section.course
                term = section.term
                grade = enrollment.grade
                
                if grade:
                    grade_data = {
                        'term': term.code,
                        'course_code': course.code,
                        'course_name': course.name,
                        'credits': course.credits,
                        'score_10': grade.total_score_10,
                        'score_4': grade.total_score_4,
                        'letter_grade': grade.letter_grade,
                        'is_passed': grade.is_passed
                    }
                    student_data['grades'].append(grade_data)
            
            result.append(student_data)
        
        # Export to JSON
        with open('sample_grades.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Exported sample grades for {len(result)} students to sample_grades.json")
        
        # Print summary
        for student_data in result:
            print(f"\n{student_data['student_code']} - {student_data['full_name']}")
            print(f"  GPA: {student_data['gpa_10']:.2f}/10 ({student_data['gpa_4']:.2f}/4)")
            print(f"  Tổng tín chỉ: {student_data['total_credits']}")
            print(f"  Số môn đã học: {len(student_data['grades'])}")
            
            # Tính điểm TB từ grades
            if student_data['grades']:
                scores = [g['score_10'] for g in student_data['grades'] if g['score_10'] is not None]
                if scores:
                    avg = sum(scores) / len(scores)
                    print(f"  Điểm TB từ grades: {avg:.2f}/10")
        
    finally:
        db.close()

if __name__ == '__main__':
    export_sample_grades()
