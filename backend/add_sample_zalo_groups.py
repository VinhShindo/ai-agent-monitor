"""
Script to add sample Zalo groups for testing
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal
from app.models.zalo_agent import ZaloGroup, ZaloGroupMember
from app.models.lecturer import Lecturer
from app.models.student import Student

def add_sample_zalo_groups():
    db = SessionLocal()
    try:
        # Get first lecturer
        lecturer = db.query(Lecturer).first()
        if not lecturer:
            print("❌ Không tìm thấy giảng viên nào trong database")
            return
        
        print(f"✅ Tìm thấy giảng viên: ID={lecturer.id}, Code={lecturer.lecturer_code}")
        
        # Check if groups already exist
        existing = db.query(ZaloGroup).filter(ZaloGroup.lecturer_id == lecturer.id).count()
        if existing > 0:
            print(f"ℹ️  Đã có {existing} nhóm Zalo cho giảng viên này")
            return
        
        # Create sample groups
        groups_data = [
            {
                "zalo_group_id": "group_cntt_k19",
                "name": "CNTT K19 - Lập trình Web",
                "course_code": "IT3080",
                "class_code": "CNTT.K19",
                "description": "Nhóm Zalo lớp Lập trình Web - CNTT K19"
            },
            {
                "zalo_group_id": "group_khmt_k18",
                "name": "KHMT K18 - Cấu trúc dữ liệu",
                "course_code": "IT2040",
                "class_code": "KHMT.K18",
                "description": "Nhóm Zalo lớp Cấu trúc dữ liệu - KHMT K18"
            },
            {
                "zalo_group_id": "group_httt_k19",
                "name": "HTTT K19 - Cơ sở dữ liệu",
                "course_code": "IT3090",
                "class_code": "HTTT.K19",
                "description": "Nhóm Zalo lớp Cơ sở dữ liệu - HTTT K19"
            }
        ]
        
        created_groups = []
        for group_data in groups_data:
            group = ZaloGroup(
                lecturer_id=lecturer.id,
                **group_data
            )
            db.add(group)
            db.flush()  # Get ID
            created_groups.append(group)
            print(f"✅ Tạo nhóm: {group.name} (ID: {group.zalo_group_id})")
        
        # Add some sample members to first group
        students = db.query(Student).limit(5).all()
        if students and created_groups:
            first_group = created_groups[0]
            for student in students:
                member = ZaloGroupMember(
                    group_id=first_group.id,
                    student_id=student.id,
                    role="member"
                )
                db.add(member)
            print(f"✅ Thêm {len(students)} sinh viên vào nhóm {first_group.name}")
        
        db.commit()
        print(f"\n🎉 Đã tạo {len(created_groups)} nhóm Zalo mẫu!")
        print("\nBạn có thể test với câu hỏi:")
        print("- 'Cho tôi danh sách nhóm Zalo'")
        print("- 'Nhóm Zalo nào có nhiều sinh viên nhất?'")
        print("- 'Gửi tin nhắn nhắc nhở nộp bài tập đến nhóm CNTT K19'")
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    add_sample_zalo_groups()
