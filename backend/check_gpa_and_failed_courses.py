"""
Kiểm tra GPA hệ 4 và học phần chưa đạt
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import SessionLocal
from app.models.student import Student


def check_gpa_conversion():
    """Kiểm tra chuyển đổi GPA"""
    db: Session = SessionLocal()
    
    try:
        print("=" * 80)
        print("KIỂM TRA GPA VÀ HỌC PHẦN CHƯA ĐẠT")
        print("=" * 80)
        
        # Thống kê GPA
        print("\n1. THỐNG KÊ GPA:")
        avg_gpa_10 = db.query(func.avg(Student.gpa_10)).scalar()
        avg_gpa_4 = db.query(func.avg(Student.gpa_4)).scalar()
        
        print(f"   GPA hệ 10 trung bình: {avg_gpa_10:.2f}")
        print(f"   GPA hệ 4 trung bình: {avg_gpa_4:.2f}")
        
        # Phân bố GPA hệ 4
        print("\n2. PHÂN BỐ GPA HỆ 4:")
        gpa_ranges = [
            (4.0, 4.0, "Xuất sắc (4.0)"),
            (3.7, 3.9, "Giỏi (3.7-3.9)"),
            (3.5, 3.6, "Khá giỏi (3.5-3.6)"),
            (3.0, 3.4, "Khá (3.0-3.4)"),
            (2.5, 2.9, "Trung bình khá (2.5-2.9)"),
            (2.0, 2.4, "Trung bình (2.0-2.4)"),
            (1.0, 1.9, "Yếu (1.0-1.9)"),
            (0.0, 0.9, "Kém (< 1.0)")
        ]
        
        for min_gpa, max_gpa, label in gpa_ranges:
            count = db.query(Student).filter(
                Student.gpa_4 >= min_gpa,
                Student.gpa_4 <= max_gpa
            ).count()
            print(f"   {label}: {count} sinh viên")
        
        # Thống kê học phần chưa đạt
        print("\n3. THỐNG KÊ HỌC PHẦN CHƯA ĐẠT:")
        total_students = db.query(Student).count()
        students_with_failed = db.query(Student).filter(
            Student.failed_courses.isnot(None),
            Student.failed_courses != ''
        ).count()
        students_no_failed = total_students - students_with_failed
        
        print(f"   Tổng số sinh viên: {total_students}")
        print(f"   Có học phần chưa đạt: {students_with_failed} ({students_with_failed/total_students*100:.1f}%)")
        print(f"   Không có học phần chưa đạt: {students_no_failed} ({students_no_failed/total_students*100:.1f}%)")
        
        # Mẫu sinh viên
        print("\n4. MẪU SINH VIÊN (5 sinh viên có học phần chưa đạt):")
        students = db.query(Student).filter(
            Student.failed_courses.isnot(None),
            Student.failed_courses != ''
        ).limit(5).all()
        
        for student in students:
            print(f"\n   Mã SV: {student.student_code}")
            print(f"   Họ tên: {student.user.full_name}")
            print(f"   GPA 10: {student.gpa_10} -> GPA 4: {student.gpa_4}")
            print(f"   Tín chỉ: {student.total_credits_earned}")
            if student.failed_courses:
                failed_list = student.failed_courses.split(';')
                print(f"   Học phần chưa đạt ({len(failed_list)} môn):")
                for course in failed_list[:3]:  # Chỉ hiển thị 3 môn đầu
                    if course.strip():
                        print(f"     - {course.strip()}")
                if len(failed_list) > 3:
                    print(f"     ... và {len(failed_list) - 3} môn khác")
        
        # Kiểm tra chuyển đổi GPA
        print("\n5. KIỂM TRA CHUYỂN ĐỔI GPA (10 sinh viên ngẫu nhiên):")
        students = db.query(Student).limit(10).all()
        
        print(f"\n   {'Mã SV':<12} {'GPA 10':<8} {'GPA 4':<8} {'Xếp loại'}")
        print("   " + "-" * 50)
        
        for student in students:
            xep_loai = ""
            if student.gpa_4 >= 3.7:
                xep_loai = "Giỏi"
            elif student.gpa_4 >= 3.0:
                xep_loai = "Khá"
            elif student.gpa_4 >= 2.0:
                xep_loai = "Trung bình"
            else:
                xep_loai = "Yếu"
            
            print(f"   {student.student_code:<12} {student.gpa_10:<8.2f} {student.gpa_4:<8.2f} {xep_loai}")
        
        print("\n" + "=" * 80)
        print("✓ KIỂM TRA HOÀN TẤT")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n✗ LỖI: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


if __name__ == '__main__':
    check_gpa_conversion()
