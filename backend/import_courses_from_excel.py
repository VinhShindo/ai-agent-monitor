"""
Script import thông tin môn học từ file Excel
Parse từ header của file điểm để lấy mã môn, tên môn, số tín chỉ
"""

import pandas as pd
import os
import re
from typing import Dict, List, Set
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.academic import Course
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CourseImporter:
    """Import môn học từ Excel files"""
    
    def __init__(self, data_folder: str):
        self.data_folder = data_folder
        self.db: Session = SessionLocal()
        self.courses_found: Set[str] = set()
        
    def close(self):
        """Đóng database session"""
        self.db.close()
    
    def parse_course_info(self, course_str: str) -> Dict:
        """
        Parse thông tin môn học từ chuỗi
        VD: 'FIT4001- Nhập môn công nghệ thông tin' 
            -> {'code': 'FIT4001', 'name': 'Nhập môn công nghệ thông tin'}
        """
        if pd.isna(course_str) or not course_str:
            return None
        
        # Format: "CODE- Name" hoặc "CODE - Name"
        match = re.match(r'([A-Z]+\d+)\s*-\s*(.+)', str(course_str))
        if match:
            return {
                'code': match.group(1).strip(),
                'name': match.group(2).strip()
            }
        return None
    
    def extract_courses_from_file(self, filepath: str) -> List[Dict]:
        """
        Extract thông tin môn học từ một file Excel
        Trả về list các dict chứa thông tin môn học
        """
        courses = []
        
        try:
            # Đọc file không có header
            df = pd.read_excel(filepath, header=None)
            
            # Row 3 (index 3): Tên môn học
            # Row 4 (index 4): Số tín chỉ
            course_row = df.iloc[3]
            credit_row = df.iloc[4]
            
            for col_idx in range(len(course_row)):
                course_str = course_row.iloc[col_idx]
                credit_val = credit_row.iloc[col_idx]
                
                # Parse course info
                course_info = self.parse_course_info(course_str)
                if not course_info:
                    continue
                
                # Parse credits
                try:
                    credits = int(credit_val) if pd.notna(credit_val) else 3
                except:
                    credits = 3
                
                course_info['credits'] = credits
                
                # Tránh trùng lặp
                if course_info['code'] not in self.courses_found:
                    courses.append(course_info)
                    self.courses_found.add(course_info['code'])
            
        except Exception as e:
            logger.error(f"Error extracting courses from {filepath}: {e}")
        
        return courses
    
    def import_course(self, course_info: Dict) -> Course:
        """Import hoặc update một môn học"""
        course_code = course_info['code']
        course_name = course_info['name']
        credits = course_info['credits']
        
        # Kiểm tra môn học đã tồn tại
        course = self.db.query(Course).filter(Course.code == course_code).first()
        
        if course:
            # Update nếu thông tin khác
            if course.name != course_name or course.credits != credits:
                logger.info(f"Updating course: {course_code}")
                course.name = course_name
                course.credits = credits
        else:
            # Tạo mới
            course = Course(
                code=course_code,
                name=course_name,
                credits=credits,
                is_active=True
            )
            self.db.add(course)
            logger.info(f"Created course: {course_code} - {course_name} ({credits} TC)")
        
        return course
    
    def import_all_files(self, dry_run: bool = False):
        """Import môn học từ tất cả các file Excel"""
        files = [f for f in os.listdir(self.data_folder) if f.endswith('.xlsx')]
        
        logger.info(f"Found {len(files)} Excel files")
        logger.info("=" * 80)
        
        all_courses = []
        
        # Extract courses từ tất cả các file
        for filename in sorted(files):
            filepath = os.path.join(self.data_folder, filename)
            logger.info(f"Processing: {filename}")
            
            courses = self.extract_courses_from_file(filepath)
            all_courses.extend(courses)
            logger.info(f"  Found {len(courses)} unique courses")
        
        logger.info("=" * 80)
        logger.info(f"Total unique courses found: {len(self.courses_found)}")
        logger.info("=" * 80)
        
        # Import vào database
        courses_imported = 0
        courses_updated = 0
        
        for course_info in all_courses:
            try:
                course = self.import_course(course_info)
                if course.id:
                    courses_updated += 1
                else:
                    courses_imported += 1
            except Exception as e:
                logger.error(f"Error importing course {course_info['code']}: {e}")
        
        if not dry_run:
            self.db.commit()
            logger.info("✓ Committed changes to database")
        else:
            self.db.rollback()
            logger.info("✓ Dry run completed, no changes committed")
        
        logger.info("=" * 80)
        logger.info(f"Summary: {courses_imported} created, {courses_updated} updated")
        logger.info("=" * 80)


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Import courses from Excel files')
    parser.add_argument('--data-folder', type=str, 
                       default=r'C:\Users\vieth\Desktop\NCKH2026\data',
                       help='Path to folder containing Excel files')
    parser.add_argument('--dry-run', action='store_true', 
                       help='Run without committing to database')
    
    args = parser.parse_args()
    
    importer = CourseImporter(args.data_folder)
    
    try:
        importer.import_all_files(dry_run=args.dry_run)
    finally:
        importer.close()


if __name__ == '__main__':
    main()
