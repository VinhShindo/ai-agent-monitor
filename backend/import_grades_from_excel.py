"""
Script import điểm từng môn học từ file Excel
Parse từ các cột điểm trong file để tạo Enrollment và Grade
"""

import pandas as pd
import os
import re
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.student import Student, Enrollment, Grade
from app.models.academic import Course, Term, CourseSection, Cohort, Major
from app.models.user import User
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GradeImporter:
    """Import điểm từng môn từ Excel files"""
    
    def __init__(self, data_folder: str):
        self.data_folder = data_folder
        self.db: Session = SessionLocal()
        
        # Cache
        self.courses_cache: Dict[str, Course] = {}
        self.terms_cache: Dict[str, Term] = {}
        self.sections_cache: Dict[str, CourseSection] = {}
        
    def close(self):
        """Đóng database session"""
        self.db.close()
    
    def parse_course_code(self, course_str: str) -> Optional[str]:
        """Parse mã môn học từ chuỗi - hỗ trợ nhiều format khác nhau"""
        if pd.isna(course_str) or not course_str:
            return None
        
        course_str = str(course_str).strip()
        
        # Tách phần trước dấu '-'
        if '-' in course_str:
            code_part = course_str.split('-')[0].strip()
            # Loại bỏ khoảng trắng
            code_part = code_part.replace(' ', '')
            return code_part if code_part else None
        
        return None
    
    def get_or_create_term(self, cohort_code: str, semester: int) -> Term:
        """Lấy hoặc tạo term (học kỳ)"""
        # Format: K19-1, K19-2, etc.
        term_code = f"{cohort_code}-{semester}"
        
        if term_code in self.terms_cache:
            return self.terms_cache[term_code]
        
        term = self.db.query(Term).filter(Term.code == term_code).first()
        if not term:
            # Parse year từ cohort (K19 -> 2019)
            year_match = re.match(r'K(\d+)', cohort_code)
            if year_match:
                cohort_year = int(year_match.group(1))
                academic_year = 2000 + cohort_year
            else:
                academic_year = 2019
            
            term = Term(
                code=term_code,
                name=f"Học kỳ {semester} - {cohort_code}",
                academic_year=f"{academic_year}-{academic_year+1}",
                semester=semester,
                is_current=False
            )
            self.db.add(term)
            self.db.flush()
            logger.info(f"Created term: {term_code}")
        
        self.terms_cache[term_code] = term
        return term
    
    def get_or_create_section(self, course: Course, term: Term, section_code: str) -> CourseSection:
        """Lấy hoặc tạo course section"""
        cache_key = f"{course.code}-{term.code}-{section_code}"
        
        if cache_key in self.sections_cache:
            return self.sections_cache[cache_key]
        
        section = self.db.query(CourseSection).filter(
            CourseSection.code == section_code,
            CourseSection.course_id == course.id,
            CourseSection.term_id == term.id
        ).first()
        
        if not section:
            section = CourseSection(
                code=section_code,
                course_id=course.id,
                term_id=term.id,
                max_students=100,
                current_students=0,
                status="open"
            )
            self.db.add(section)
            self.db.flush()
            logger.debug(f"Created section: {section_code}")
        
        self.sections_cache[cache_key] = section
        return section

    def parse_score(self, score_str) -> Optional[float]:
        """Parse điểm từ string, xử lý dấu phẩy và các trường hợp đặc biệt"""
        if pd.isna(score_str):
            return None
        
        score_str = str(score_str).strip()
        if not score_str or score_str == 'nan':
            return None
        
        # Xử lý trường hợp có nhiều điểm (VD: "0 ; 7,5" -> lấy điểm sau)
        if ';' in score_str:
            parts = score_str.split(';')
            score_str = parts[-1].strip()
        
        # Thay dấu phẩy thành dấu chấm
        score_str = score_str.replace(',', '.')
        
        try:
            return float(score_str)
        except:
            return None
    
    def convert_letter_to_4scale(self, letter_grade: str) -> Optional[float]:
        """Chuyển điểm chữ sang hệ 4"""
        if pd.isna(letter_grade):
            return None
        
        grade_map = {
            'A+': 4.0, 'A': 3.7,
            'B+': 3.5, 'B': 3.0,
            'C+': 2.5, 'C': 2.0,
            'D+': 1.5, 'D': 1.0,
            'F': 0.0
        }
        
        return grade_map.get(str(letter_grade).strip(), None)
    
    def extract_course_grades_from_file(self, filepath: str, cohort_code: str) -> List[Dict]:
        """
        Extract thông tin điểm từ file Excel
        Trả về list các dict chứa thông tin điểm
        """
        try:
            # Đọc file
            df_header = pd.read_excel(filepath, header=None, nrows=6)
            df_data = pd.read_excel(filepath, header=5)
            
            # Row 2: Kỳ học
            # Row 3: Môn học
            # Row 5: Header (CC, KT1, KT2, Thi, TBCMH, Chữ, Số, Ghi chú)
            
            semester_row = df_header.iloc[2]
            course_row = df_header.iloc[3]
            
            # Parse thông tin môn học và vị trí cột
            courses_info = []
            current_course = None
            current_semester = None
            col_start = None
            
            for col_idx in range(len(course_row)):
                # Kiểm tra kỳ học
                semester_val = semester_row.iloc[col_idx]
                if pd.notna(semester_val) and str(semester_val).isdigit():
                    current_semester = int(semester_val)
                
                # Kiểm tra môn học
                course_val = course_row.iloc[col_idx]
                if pd.notna(course_val) and isinstance(course_val, str) and '-' in course_val:
                    # Lưu course trước đó
                    if current_course:
                        courses_info.append({
                            'course_code': current_course,
                            'semester': current_semester if current_semester is not None else 0,
                            'col_start': col_start,
                            'col_end': col_idx - 1
                        })
                    
                    # Bắt đầu course mới
                    current_course = self.parse_course_code(course_val)
                    col_start = col_idx
            
            # Thêm course cuối cùng
            if current_course:
                courses_info.append({
                    'course_code': current_course,
                    'semester': current_semester if current_semester is not None else 0,
                    'col_start': col_start,
                    'col_end': len(course_row) - 1
                })
            
            logger.info(f"Found {len(courses_info)} courses with grades in file")
            
            # Parse điểm cho từng sinh viên
            grades_data = []
            
            for idx, row in df_data.iterrows():
                student_code = str(row.get('Mã SV', '')).strip()
                if not student_code or student_code == 'nan':
                    continue
                
                # Parse điểm từng môn
                for course_info in courses_info:
                    course_code = course_info['course_code']
                    semester = course_info['semester']
                    col_start = course_info['col_start']
                    
                    # Lấy điểm từ các cột (giả sử: CC, KT1/KT11, KT2, Thi, TBCMH, Chữ, Số)
                    # Cột bắt đầu từ col_start
                    try:
                        # Tìm các cột điểm trong khoảng cột của môn này
                        cc_val = None
                        mid_val = None
                        final_val = None
                        tbcmh_val = None
                        letter_grade = None
                        score_4 = None
                        
                        # Duyệt các cột trong khoảng của môn học
                        for offset in range(8):  # Tối đa 8 cột cho mỗi môn
                            col_idx = col_start + offset
                            if col_idx >= len(df_data.columns):
                                break
                            col_name = str(df_data.columns[col_idx])
                            val = row.iloc[col_idx]
                            
                            if 'CC' in col_name:
                                cc_val = self.parse_score(val)
                            elif 'KT1' in col_name or 'Giữa kỳ' in col_name:
                                # Lấy KT1 hoặc KT11 làm điểm giữa kỳ
                                mid_val = self.parse_score(val)
                            elif 'Thi' in col_name or 'Cuối kỳ' in col_name:
                                final_val = self.parse_score(val)
                            elif 'TBCMH' in col_name:
                                tbcmh_val = self.parse_score(val)
                            elif 'Chữ' in col_name:
                                letter_grade = str(val).strip() if pd.notna(val) else None
                            elif col_name == 'Số' or 'Số.' in col_name:
                                score_4 = self.parse_score(val)
                    
                        # Nếu có bất kỳ đầu điểm nào thì lưu
                        if any(v is not None for v in [cc_val, mid_val, final_val, tbcmh_val, letter_grade]):
                            grades_data.append({
                                'student_code': student_code,
                                'course_code': course_code,
                                'semester': semester,
                                'attendance_score': cc_val,
                                'midterm_score': mid_val,
                                'final_score': final_val,
                                'total_score_10': tbcmh_val,
                                'letter_grade': letter_grade,
                                'total_score_4': score_4 if score_4 else self.convert_letter_to_4scale(letter_grade),
                                'is_passed': letter_grade not in ['F', None] if letter_grade else (tbcmh_val >= 4.0 if tbcmh_val else False)
                            })
                    
                    except Exception as e:
                        logger.debug(f"Error parsing grade for {student_code} - {course_code}: {e}")
                        continue
            
            logger.info(f"Extracted {len(grades_data)} grade records")
            return grades_data
            
        except Exception as e:
            logger.error(f"Error extracting grades from {filepath}: {e}")
            import traceback
            traceback.print_exc()
            return []

    def import_grade(self, grade_data: Dict, cohort_code: str) -> bool:
        """Import một bản ghi điểm"""
        try:
            student_code = grade_data['student_code']
            course_code = grade_data['course_code']
            semester = grade_data['semester']
            
            # Tìm student
            student = self.db.query(Student).filter(Student.student_code == student_code).first()
            if not student:
                logger.warning(f"Student {student_code} not found")
                return False
            
            # Tìm course
            course = self.db.query(Course).filter(Course.code == course_code).first()
            if not course:
                logger.warning(f"Course {course_code} not found")
                return False
            
            # Get or create term
            term = self.get_or_create_term(cohort_code, semester)
            
            # Get or create section
            section_code = f"{course_code}-01"  # Default section
            section = self.get_or_create_section(course, term, section_code)
            
            # Kiểm tra enrollment đã tồn tại
            enrollment = self.db.query(Enrollment).filter(
                Enrollment.student_id == student.id,
                Enrollment.section_id == section.id
            ).first()
            
            if not enrollment:
                # Tạo enrollment mới
                enrollment = Enrollment(
                    student_id=student.id,
                    section_id=section.id,
                    status="completed",
                    enrolled_by="import"
                )
                self.db.add(enrollment)
                self.db.flush()
            
            # Kiểm tra grade đã tồn tại
            grade = self.db.query(Grade).filter(
                Grade.enrollment_id == enrollment.id
            ).first()
            
            if grade:
                # Update
                grade.attendance_score = grade_data.get('attendance_score')
                grade.midterm1_score = grade_data.get('midterm_score')
                grade.final_score = grade_data.get('final_score')
                grade.total_score_10 = grade_data.get('total_score_10')
                grade.total_score_4 = grade_data.get('total_score_4')
                grade.letter_grade = grade_data.get('letter_grade')
                grade.is_passed = grade_data.get('is_passed', False)
            else:
                # Tạo mới
                grade = Grade(
                    student_id=student.id,
                    enrollment_id=enrollment.id,
                    attendance_score=grade_data.get('attendance_score'),
                    midterm1_score=grade_data.get('midterm_score'),
                    final_score=grade_data.get('final_score'),
                    total_score_10=grade_data.get('total_score_10'),
                    total_score_4=grade_data.get('total_score_4'),
                    letter_grade=grade_data.get('letter_grade'),
                    is_passed=grade_data.get('is_passed', False)
                )
                self.db.add(grade)
                self.db.flush()
                
            return True
            
        except Exception as e:
            logger.error(f"Error importing grade: {e}")
            return False
    
    def import_file(self, filename: str, dry_run: bool = False):
        """Import điểm từ một file"""
        filepath = os.path.join(self.data_folder, filename)
        
        if not os.path.exists(filepath):
            logger.error(f"File not found: {filepath}")
            return
        
        logger.info(f"Processing file: {filename}")
        
        # Parse cohort từ dữ liệu trong file
        df = pd.read_excel(filepath, header=5, nrows=1)
        class_str = str(df.iloc[0].get('Lớp', '')).strip()
        match = re.match(r'([A-Z]+)\s+(\d+)\s*-\s*\d+', class_str)
        if not match:
            logger.error(f"Cannot parse cohort from file {filename}")
            return
        
        cohort_code = f"K{match.group(2)}"
        logger.info(f"Cohort: {cohort_code}")
        
        # Extract grades
        grades_data = self.extract_course_grades_from_file(filepath, cohort_code)
        
        # Deduplicate grades: keep only one per student-course-semester
        dedup_grades = {}
        for gd in grades_data:
            key = (gd['student_code'], gd['course_code'], gd['semester'])
            # If multiple exist, maybe take the one with highest score
            if key not in dedup_grades:
                dedup_grades[key] = gd
            else:
                existing = dedup_grades[key]
                if gd.get('total_score_10') and (not existing.get('total_score_10') or gd['total_score_10'] > existing['total_score_10']):
                    dedup_grades[key] = gd
        grades_data = list(dedup_grades.values())
        
        # Import grades
        success_count = 0
        failed_count = 0
        
        for grade_data in grades_data:
            if self.import_grade(grade_data, cohort_code):
                success_count += 1
            else:
                failed_count += 1
        
        if not dry_run:
            self.db.commit()
            logger.info(f"✓ Committed changes to database")
        else:
            self.db.rollback()
            logger.info(f"✓ Dry run completed, no changes committed")
        
        logger.info(f"Summary: {success_count} imported, {failed_count} failed")
    
    def import_all_files(self, dry_run: bool = False):
        """Import điểm từ tất cả các file"""
        files = [f for f in os.listdir(self.data_folder) if f.endswith('.xlsx')]
        
        logger.info(f"Found {len(files)} Excel files")
        logger.info("=" * 80)
        
        for filename in sorted(files):
            try:
                self.import_file(filename, dry_run=dry_run)
            except Exception as e:
                logger.error(f"Error processing {filename}: {e}")
                self.db.rollback()
                continue
        
        logger.info("=" * 80)
        logger.info("✓ All files processed")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Import grades from Excel files')
    parser.add_argument('--data-folder', type=str, 
                       default=r'C:\Users\vieth\Desktop\NCKH2026\data',
                       help='Path to folder containing Excel files')
    parser.add_argument('--file', type=str, help='Import specific file only')
    parser.add_argument('--dry-run', action='store_true', 
                       help='Run without committing to database')
    
    args = parser.parse_args()
    
    importer = GradeImporter(args.data_folder)
    
    try:
        if args.file:
            importer.import_file(args.file, dry_run=args.dry_run)
        else:
            importer.import_all_files(dry_run=args.dry_run)
    finally:
        importer.close()


if __name__ == '__main__':
    main()
