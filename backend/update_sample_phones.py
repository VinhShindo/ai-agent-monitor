#!/usr/bin/env python3
"""
Update sample phone numbers for testing Zalo integration
This script updates a few students with real phone numbers
"""

from app.database import SessionLocal
from app.models.student import Student
from app.models.user import User

def update_sample_phones():
    """Update sample students with test phone numbers"""
    db = SessionLocal()
    
    try:
        # Get first 5 students from D16CNTT1
        students = db.query(Student).join(User).filter(
            Student.student_code.like("1671040%")
        ).limit(5).all()
        
        # Sample phone numbers (you can replace with real ones)
        sample_phones = [
            "0337347208",  # Real number from user
            "0987654321",
            "0912345678",
            "0909090909",
            "0888888888",
        ]
        
        print("Updating phone numbers for testing...")
        print("="*60)
        
        for i, student in enumerate(students):
            if student.user:
                old_phone = student.user.zalo_phone
                new_phone = sample_phones[i] if i < len(sample_phones) else f"09{i:08d}"
                
                student.user.zalo_phone = new_phone
                student.user.phone = new_phone  # Sync both fields
                
                print(f"{i+1}. {student.user.full_name} ({student.student_code})")
                print(f"   Old: {old_phone} → New: {new_phone}")
        
        db.commit()
        
        print("\n" + "="*60)
        print(f"✅ Updated {len(students)} students with test phone numbers")
        print("\nNow try creating a Zalo group again to see the phone numbers!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_sample_phones()
