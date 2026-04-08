"""
Script xóa toàn bộ dữ liệu sinh viên để import lại
CẢNH BÁO: Script này sẽ XÓA tất cả dữ liệu sinh viên!
"""

from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.student import Student, Enrollment, Grade, Attendance
from app.models.academic import ClassAdmin, Cohort, Major, Course
from app.models.user import User, Role
import sys


def reset_student_data(confirm: bool = False):
    """Xóa toàn bộ dữ liệu sinh viên"""
    
    if not confirm:
        print("=" * 80)
        print("CẢNH BÁO: Script này sẽ XÓA TOÀN BỘ dữ liệu sinh viên!")
        print("=" * 80)
        print("\nDữ liệu sẽ bị xóa:")
        print("  - Students")
        print("  - Users (chỉ role student)")
        print("  - Enrollments")
        print("  - Grades")
        print("  - Attendances")
        print("  - Class Admins")
        print("  - Cohorts")
        print("  - Majors")
        print("\nDữ liệu GIỮ NGUYÊN:")
        print("  - Roles (admin, staff, lecturer, advisor)")
        print("  - Users (admin, staff, lecturer, advisor)")
        print("  - Courses")
        print("  - Terms")
        print("  - Course Sections")
        
        response = input("\nBạn có chắc chắn muốn tiếp tục? (yes/no): ")
        if response.lower() != 'yes':
            print("Đã hủy.")
            return
    
    db: Session = SessionLocal()
    
    try:
        print("\nĐang xóa dữ liệu...")
        
        # 1. Xóa Attendances
        count = db.query(Attendance).delete()
        print(f"✓ Đã xóa {count} attendance records")
        
        # 2. Xóa Grades
        count = db.query(Grade).delete()
        print(f"✓ Đã xóa {count} grade records")
        
        # 3. Xóa Enrollments
        count = db.query(Enrollment).delete()
        print(f"✓ Đã xóa {count} enrollment records")
        
        # 4. Xóa Students
        count = db.query(Student).delete()
        print(f"✓ Đã xóa {count} students")
        
        # 5. Xóa Users có role student
        student_role = db.query(Role).filter(Role.name == "student").first()
        if student_role:
            count = db.query(User).filter(User.role_id == student_role.id).delete()
            print(f"✓ Đã xóa {count} student users")
        
        # 6. Xóa Class Admins
        count = db.query(ClassAdmin).delete()
        print(f"✓ Đã xóa {count} class admins")
        
        # 7. Xóa Cohorts
        count = db.query(Cohort).delete()
        print(f"✓ Đã xóa {count} cohorts")
        
        # 8. Xóa Majors
        count = db.query(Major).delete()
        print(f"✓ Đã xóa {count} majors")
        
        db.commit()
        print("\n✓ Đã xóa toàn bộ dữ liệu sinh viên thành công!")
        print("Bạn có thể chạy import_student_data.py để import lại.")
        
    except Exception as e:
        db.rollback()
        print(f"\n✗ LỖI: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Reset student data')
    parser.add_argument('--confirm', action='store_true', 
                       help='Skip confirmation prompt')
    args = parser.parse_args()
    
    reset_student_data(confirm=args.confirm)
