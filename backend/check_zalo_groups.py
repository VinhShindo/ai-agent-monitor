"""
Check Zalo groups in database
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal
from app.models.zalo_agent import ZaloGroup, ZaloGroupMember
from app.models.lecturer import Lecturer
from app.models.user import User

def check_groups():
    db = SessionLocal()
    
    try:
        # Get all groups
        groups = db.query(ZaloGroup).all()
        
        print(f"\n📋 Found {len(groups)} Zalo groups in database:")
        for g in groups:
            print(f"\n  Group ID: {g.id}")
            print(f"  Name: {g.name}")
            print(f"  Zalo Group ID: {g.zalo_group_id}")
            print(f"  Lecturer ID: {g.lecturer_id}")
            print(f"  Course Code: {g.course_code}")
            print(f"  Class Code: {g.class_code}")
            print(f"  Is Active: {g.is_active}")
            print(f"  Created: {g.created_at}")
            
            # Get lecturer info
            if g.lecturer_id:
                lecturer = db.query(Lecturer).filter(Lecturer.id == g.lecturer_id).first()
                if lecturer:
                    user = db.query(User).filter(User.id == lecturer.user_id).first()
                    if user:
                        print(f"  Lecturer: {user.full_name} ({user.email})")
            
            # Get member count
            member_count = db.query(ZaloGroupMember).filter(
                ZaloGroupMember.group_id == g.id,
                ZaloGroupMember.is_active == True
            ).count()
            print(f"  Members: {member_count}")
        
        # Check lecturers
        print(f"\n👨‍🏫 Lecturers in database:")
        lecturers = db.query(Lecturer).all()
        for lec in lecturers:
            user = db.query(User).filter(User.id == lec.user_id).first()
            if user:
                print(f"  - ID {lec.id}: {user.full_name} ({user.email})")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    check_groups()
