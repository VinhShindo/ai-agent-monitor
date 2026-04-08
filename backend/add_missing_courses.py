"""
Add missing courses to database
"""

import pandas as pd
import os
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.academic import Course

def extract_all_courses(data_folder: str):
    """Extract all unique courses from Excel files"""
    all_courses = {}
    
    files = [f for f in os.listdir(data_folder) if f.endswith('.xlsx')]
    
    for filename in files:
        filepath = os.path.join(data_folder, filename)
        
        try:
            df = pd.read_excel(filepath, header=None, nrows=5)
            course_row = df.iloc[3]
            credit_row = df.iloc[4]
            
            for col_idx in range(len(course_row)):
                course_val = course_row.iloc[col_idx]
                credit_val = credit_row.iloc[col_idx]
                
                if pd.notna(course_val) and isinstance(course_val, str) and '-' in course_val:
                    # Parse course code - lấy phần trước dấu '-'
                    code_part = course_val.split('-')[0].strip().replace(' ', '')
                    name_part = course_val.split('-', 1)[1].strip() if len(course_val.split('-')) > 1 else ''
                    
                    # Parse credits
                    credits = 0
                    if pd.notna(credit_val):
                        try:
                            credits = int(float(credit_val))
                        except:
                            credits = 0
                    
                    if code_part and code_part not in all_courses:
                        all_courses[code_part] = {
                            'code': code_part,
                            'name': name_part,
                            'credits': credits
                        }
        
        except Exception as e:
            print(f"Error processing {filename}: {e}")
            continue
    
    return list(all_courses.values())

def add_courses_to_db(courses):
    """Add courses to database"""
    db: Session = SessionLocal()
    
    try:
        added = 0
        skipped = 0
        
        for course_data in courses:
            # Check if exists
            existing = db.query(Course).filter(Course.code == course_data['code']).first()
            
            if existing:
                skipped += 1
                continue
            
            # Add new course
            course = Course(
                code=course_data['code'],
                name=course_data['name'],
                credits=course_data['credits'],
                is_active=True
            )
            db.add(course)
            added += 1
            # print(f"Added: {course_data['code']} - {course_data['name']} ({course_data['credits']} TC)")
        
        db.commit()
        
        print(f"\n{'='*80}")
        print(f"Summary:")
        print(f"  Total courses found: {len(courses)}")
        print(f"  Added: {added}")
        print(f"  Skipped (already exists): {skipped}")
        print(f"{'='*80}")
        
    finally:
        db.close()

def main():
    """Main"""
    data_folder = r'C:\Users\vieth\Desktop\NCKH2026\data'
    
    print("Extracting courses from Excel files...")
    courses = extract_all_courses(data_folder)
    
    print(f"\nFound {len(courses)} unique courses")
    print("\nAdding to database...")
    
    add_courses_to_db(courses)

if __name__ == '__main__':
    main()
