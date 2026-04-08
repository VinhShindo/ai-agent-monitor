"""
Script kiểm tra dữ liệu sinh viên đã import
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import SessionLocal
from app.models.student import Student
from app.models.academic import Major, Cohort, ClassAdmin
from app.models.user import User, Role


def check_data():
    """Kiểm tra dữ liệu đã import"""
    db: Session = SessionLocal()
    
    try:
        print("=" * 80)
        print("KIỂM TRA DỮ LIỆU ĐÃ IMPORT")
        print("=" * 80)
        
        # 1. Kiểm tra Roles
        print("\n1. ROLES:")
        roles = db.query(Role).all()
        for role in roles:
            print(f"   - {role.name}: {role.description}")
        
        # 2. Kiểm tra Majors
        print("\n2. MAJORS (Ngành):")
        majors = db.query(Major).all()
        for major in majors:
            student_count = db.query(Student).filter(Student.major_id == major.id).count()
            print(f"   - {major.code} ({major.name}): {student_count} sinh viên")
        
        # 3. Kiểm tra Cohorts
        print("\n3. COHORTS (Khóa):")
        cohorts = db.query(Cohort).all()
        for cohort in cohorts:
            student_count = db.query(Student).filter(Student.cohort_id == cohort.id).count()
            print(f"   - {cohort.code} ({cohort.name}): {student_count} sinh viên")
        
        # 4. Kiểm tra Class Admins
        print("\n4. CLASS ADMINS (Lớp hành chính):")
        class_admins = db.query(ClassAdmin).all()
        for ca in class_admins:
            student_count = db.query(Student).filter(Student.class_admin_id == ca.id).count()
            print(f"   - {ca.code}: {student_count} sinh viên")
        
        # 5. Kiểm tra Students
        print("\n5. STUDENTS (Sinh viên):")
        total_students = db.query(Student).count()
        print(f"   Tổng số: {total_students} sinh viên")
        
        # Thống kê theo trạng thái
        print("\n   Theo trạng thái:")
        statuses = db.query(Student.enrollment_status, func.count(Student.id))\
            .group_by(Student.enrollment_status).all()
        for status, count in statuses:
            print(f"   - {status}: {count} sinh viên")
        
        # 6. Kiểm tra Users
        print("\n6. USERS:")
        total_users = db.query(User).count()
        student_users = db.query(User).join(Role).filter(Role.name == "student").count()
        print(f"   Tổng số: {total_users} users")
        print(f"   Sinh viên: {student_users} users")
        
        # 7. Hiển thị một vài sinh viên mẫu
        print("\n7. MẪU SINH VIÊN (5 sinh viên đầu tiên):")
        students = db.query(Student).limit(5).all()
        for student in students:
            print(f"\n   Mã SV: {student.student_code}")
            print(f"   Họ tên: {student.user.full_name}")
            print(f"   Email: {student.user.email}")
            print(f"   Ngày sinh: {student.date_of_birth}")
            print(f"   Lớp: {student.class_admin.code if student.class_admin else 'N/A'}")
            print(f"   Ngành: {student.major.name}")
            print(f"   Khóa: {student.cohort.code}")
            print(f"   GPA: {student.gpa_10}")
            print(f"   Tín chỉ: {student.total_credits_earned}")
            print(f"   Trạng thái: {student.enrollment_status}")
        
        # 8. Thống kê GPA
        print("\n8. THỐNG KÊ GPA:")
        avg_gpa = db.query(func.avg(Student.gpa_10)).scalar()
        max_gpa = db.query(func.max(Student.gpa_10)).scalar()
        min_gpa = db.query(func.min(Student.gpa_10)).scalar()
        print(f"   GPA trung bình: {avg_gpa:.2f}")
        print(f"   GPA cao nhất: {max_gpa:.2f}")
        print(f"   GPA thấp nhất: {min_gpa:.2f}")
        
        # 9. Thống kê tín chỉ
        print("\n9. THỐNG KÊ TÍN CHỈ:")
        avg_credits = db.query(func.avg(Student.total_credits_earned)).scalar()
        max_credits = db.query(func.max(Student.total_credits_earned)).scalar()
        min_credits = db.query(func.min(Student.total_credits_earned)).scalar()
        print(f"   Tín chỉ trung bình: {avg_credits:.1f}")
        print(f"   Tín chỉ cao nhất: {max_credits}")
        print(f"   Tín chỉ thấp nhất: {min_credits}")
        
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
    check_data()
