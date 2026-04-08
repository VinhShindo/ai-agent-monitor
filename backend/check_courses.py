"""
Script kiểm tra môn học đã import
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import SessionLocal
from app.models.academic import Course


def check_courses():
    """Kiểm tra môn học đã import"""
    db: Session = SessionLocal()
    
    try:
        print("=" * 80)
        print("DANH SÁCH MÔN HỌC ĐÃ IMPORT")
        print("=" * 80)
        
        # Tổng số môn học
        total_courses = db.query(Course).count()
        print(f"\nTổng số môn học: {total_courses}")
        
        # Thống kê theo số tín chỉ
        print("\nThống kê theo số tín chỉ:")
        credit_stats = db.query(Course.credits, func.count(Course.id))\
            .group_by(Course.credits)\
            .order_by(Course.credits)\
            .all()
        
        for credits, count in credit_stats:
            print(f"  {credits} tín chỉ: {count} môn")
        
        # Thống kê theo prefix (FIT, CSC, ENG, etc.)
        print("\nThống kê theo prefix:")
        courses = db.query(Course).all()
        prefix_count = {}
        for course in courses:
            prefix = course.code[:3]
            prefix_count[prefix] = prefix_count.get(prefix, 0) + 1
        
        for prefix, count in sorted(prefix_count.items()):
            print(f"  {prefix}xxxx: {count} môn")
        
        # Hiển thị tất cả môn học
        print("\n" + "=" * 80)
        print("CHI TIẾT CÁC MÔN HỌC")
        print("=" * 80)
        
        courses = db.query(Course).order_by(Course.code).all()
        
        for course in courses:
            print(f"\n{course.code} - {course.name}")
            print(f"  Số tín chỉ: {course.credits}")
            print(f"  Trạng thái: {'Hoạt động' if course.is_active else 'Không hoạt động'}")
        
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
    check_courses()
