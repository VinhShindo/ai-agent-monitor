"""
Export danh sách môn học ra JSON
"""

import json
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.academic import Course


def export_courses():
    """Export courses to JSON"""
    db: Session = SessionLocal()
    
    try:
        courses = db.query(Course).order_by(Course.code).all()
        
        courses_data = []
        for course in courses:
            courses_data.append({
                'code': course.code,
                'name': course.name,
                'credits': course.credits,
                'is_active': course.is_active
            })
        
        # Export to JSON
        with open('courses.json', 'w', encoding='utf-8') as f:
            json.dump(courses_data, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Exported {len(courses_data)} courses to courses.json")
        
        # Print summary
        print(f"\nTổng số môn học: {len(courses_data)}")
        
        # Count by credits
        credit_count = {}
        for c in courses_data:
            credit_count[c['credits']] = credit_count.get(c['credits'], 0) + 1
        
        print("\nThống kê theo tín chỉ:")
        for credits in sorted(credit_count.keys()):
            print(f"  {credits} TC: {credit_count[credits]} môn")
        
    finally:
        db.close()


if __name__ == '__main__':
    export_courses()
