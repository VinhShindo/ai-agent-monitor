#!/usr/bin/env python3
"""
Test script to verify Zalo group creation response
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.services.zalo_agent_executor import zalo_agent_executor
from app.models.lecturer import Lecturer

async def test_create_group():
    """Test creating a Zalo group and check response"""
    db = SessionLocal()
    
    try:
        # Get a lecturer
        lecturer = db.query(Lecturer).first()
        if not lecturer:
            print("❌ No lecturer found in database")
            return
        
        print(f"✅ Using lecturer ID: {lecturer.id}")
        
        # Test message
        message = "Tạo nhóm Zalo cho môn Lập trình IoT cho lớp D16CNTT1"
        
        print(f"\n📝 Testing message: {message}")
        print("\n" + "="*60)
        
        # Execute
        result = await zalo_agent_executor.execute(
            db=db,
            lecturer_id=lecturer.id,
            message=message,
            session_data={}
        )
        
        print("\n📊 Result:")
        print(f"Success: {result.get('success')}")
        print(f"Message: {result.get('message')}")
        
        if result.get("data"):
            data = result["data"]
            print(f"\n📋 Data:")
            print(f"  - group_id: {data.get('group_id')}")
            print(f"  - group_name: {data.get('group_name')}")
            print(f"  - member_count: {data.get('member_count')}")
            
            if "students" in data:
                students = data["students"]
                print(f"  - students: {len(students)} items")
                print(f"\n👥 First 3 students:")
                for i, student in enumerate(students[:3], 1):
                    print(f"    {i}. {student.get('full_name')} ({student.get('student_code')}) - {student.get('zalo_phone')}")
            else:
                print("  - students: NOT FOUND IN DATA ❌")
        
        print("\n" + "="*60)
        print("\n✅ Test completed!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(test_create_group())
