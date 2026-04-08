"""
Script import dữ liệu sinh viên từ file Excel
Xử lý các file theo định dạng: KHMT. K19.xlsx, CNTT. K19.xlsx, etc.
"""

import pandas as pd
import os
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine
from app.models.student import Student, Grade, Enrollment
from app.models.academic import Course, Cohort, Major, ClassAdmin, Term, CourseSection
from app.models.user import User
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StudentDataImporter:
    """Import dữ liệu sinh viên từ Excel files"""
    
    def __init__(self, data_folder: str):
        self.data_folder = data_folder
        self.db: Session = SessionLocal()
        
        # Cache để tránh query lặp lại
        self.courses_cache: Dict[str, Course] = {}
        self.majors_cache: Dict[str, Major] = {}
        self.cohorts_cache: Dict[str, Cohort] = {}
        self.class_admins_cache: Dict[str, ClassAdmin] = {}
        
    def close(self):
        """Đóng database session"""
        self.db.close()
    
    def parse_filename(self, filename: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Parse tên file để lấy major và cohort
        VD: 'KHMT. K19.xlsx' -> ('KHMT', 'K19')
            'CNTT 17-01.xlsx' -> ('CNTT', 'K17')
            'KHMT. 18.xlsx' -> ('KHMT', 'K18')
        """
        # Format 1: "MAJOR. K{YY}.xlsx"
        match = re.match(r'([A-Z]+)\.\s*K?(\d+)', filename)
        if match:
            major_code = match.group(1)
            cohort_year = match.group(2)
            return major_code, f"K{cohort_year}"
        
        # Format 2: "MAJOR YY-NN.xlsx" (VD: CNTT 17-01.xlsx)
        match = re.match(r'([A-Z]+)\s+(\d+)-\d+', filename)
        if match:
            major_code = match.group(1)
            cohort_year = match.group(2)
            return major_code, f"K{cohort_year}"
        
        return None, None

    def convert_gpa_10_to_4(self, gpa_10: float) -> float:
        """
        Chuyển đổi GPA từ hệ 10 sang hệ 4
        Theo thang điểm chuẩn:
        9.0-10.0 -> 4.0
        8.5-8.9  -> 3.7
        8.0-8.4  -> 3.5
        7.5-7.9  -> 3.0
        7.0-7.4  -> 2.5
        6.5-6.9  -> 2.0
        6.0-6.4  -> 1.5
        5.5-5.9  -> 1.0
        5.0-5.4  -> 0.5
        < 5.0    -> 0.0
        """
        if gpa_10 >= 9.0:
            return 4.0
        elif gpa_10 >= 8.5:
            return 3.7
        elif gpa_10 >= 8.0:
            return 3.5
        elif gpa_10 >= 7.5:
            return 3.0
        elif gpa_10 >= 7.0:
            return 2.5
        elif gpa_10 >= 6.5:
            return 2.0
        elif gpa_10 >= 6.0:
            return 1.5
        elif gpa_10 >= 5.5:
            return 1.0
        elif gpa_10 >= 5.0:
            return 0.5
        else:
            return 0.0
    
    def parse_class_code(self, class_str: str) -> Optional[str]:
        """
        Parse mã lớp từ chuỗi
        VD: 'KHMT 19 - 01' -> 'D19KHMT1'
            'CNTT 19 - 04' -> 'D19CNTT4'
        """
        if pd.isna(class_str) or not class_str:
            return None
        
        # Format: "MAJOR YY - NN"
        match = re.match(r'([A-Z]+)\s+(\d+)\s*-\s*(\d+)', str(class_str))
        if match:
            major_code = match.group(1)  # KHMT, CNTT, HTTT
            year = match.group(2)  # 19, 18, 17
            class_num = match.group(3).lstrip('0')  # 01 -> 1, 04 -> 4
            
            # Format: D{year}{major}{num}
            return f"D{year}{major_code}{class_num}"
        
        # Nếu đã đúng format D16CNTT1 thì giữ nguyên
        if re.match(r'D\d+[A-Z]+\d+', str(class_str)):
            return str(class_str)
        
        return None

        """
        Parse mã môn học từ chuỗi
        VD: 'FIT4001- Nhập môn công nghệ thông tin' -> 'FIT4001'
        """
        if pd.isna(course_str) or not course_str:
            return None
        match = re.match(r'([A-Z]+\d+)', str(course_str))
        return match.group(1) if match else None
    
    def parse_course_name(self, course_str: str) -> Optional[str]:
        """
        Parse tên môn học từ chuỗi
        VD: 'FIT4001- Nhập môn công nghệ thông tin' -> 'Nhập môn công nghệ thông tin'
        """
        if pd.isna(course_str) or not course_str:
            return None
        match = re.match(r'[A-Z]+\d+-?\s*(.+)', str(course_str))
        return match.group(1).strip() if match else None
    
    def get_or_create_course(self, course_code: str, course_name: str, credits: int) -> Course:
        """Lấy hoặc tạo course"""
        if course_code in self.courses_cache:
            return self.courses_cache[course_code]
        
        course = self.db.query(Course).filter(Course.code == course_code).first()
        if not course:
            course = Course(
                code=course_code,
                name=course_name,
                credits=credits,
                is_active=True
            )
            self.db.add(course)
            self.db.flush()
            logger.info(f"Created course: {course_code} - {course_name}")
        
        self.courses_cache[course_code] = course
        return course
    
    def get_or_create_major(self, major_code: str) -> Major:
        """Lấy hoặc tạo major"""
        if major_code in self.majors_cache:
            return self.majors_cache[major_code]
        
        major = self.db.query(Major).filter(Major.code == major_code).first()
        if not major:
            major_names = {
                'KHMT': 'Khoa học máy tính',
                'CNTT': 'Công nghệ thông tin',
                'HTTT': 'Hệ thống thông tin'
            }
            major = Major(
                code=major_code,
                name=major_names.get(major_code, major_code),
                is_active=True
            )
            self.db.add(major)
            self.db.flush()
            logger.info(f"Created major: {major_code}")
        
        self.majors_cache[major_code] = major
        return major
    
    def get_or_create_cohort(self, cohort_code: str) -> Cohort:
        """Lấy hoặc tạo cohort"""
        if cohort_code in self.cohorts_cache:
            return self.cohorts_cache[cohort_code]
        
        cohort = self.db.query(Cohort).filter(Cohort.code == cohort_code).first()
        if not cohort:
            year_match = re.match(r'K(\d+)', cohort_code)
            start_year = 2000 + int(year_match.group(1)) if year_match else 2019
            
            cohort = Cohort(
                code=cohort_code,
                name=f"Khóa {cohort_code}",
                start_year=start_year,
                total_credits=141,
                is_active=True
            )
            self.db.add(cohort)
            self.db.flush()
            logger.info(f"Created cohort: {cohort_code}")
        
        self.cohorts_cache[cohort_code] = cohort
        return cohort

    def get_or_create_class_admin(self, class_code: str, cohort: Cohort, major: Major) -> ClassAdmin:
        """Lấy hoặc tạo class admin"""
        if class_code in self.class_admins_cache:
            return self.class_admins_cache[class_code]
        
        class_admin = self.db.query(ClassAdmin).filter(ClassAdmin.code == class_code).first()
        if not class_admin:
            class_admin = ClassAdmin(
                code=class_code,
                name=class_code,
                cohort_id=cohort.id,
                major_id=major.id
            )
            self.db.add(class_admin)
            self.db.flush()
            logger.info(f"Created class admin: {class_code}")
        
        self.class_admins_cache[class_code] = class_admin
        return class_admin
    
    def parse_excel_file(self, filepath: str) -> pd.DataFrame:
        """
        Đọc và parse file Excel
        Trả về DataFrame với dữ liệu đã được làm sạch
        """
        # Đọc file không có header
        df = pd.read_excel(filepath, header=None)
        
        # Tìm dòng header chính (dòng có "Mã SV")
        header_row = None
        for idx, row in df.iterrows():
            if 'Mã SV' in str(row[0]):
                header_row = idx
                break
        
        if header_row is None:
            raise ValueError(f"Không tìm thấy header row trong file {filepath}")
        
        # Đọc lại với header đúng
        df = pd.read_excel(filepath, header=header_row)
        
        return df
    
    def extract_course_columns(self, df: pd.DataFrame) -> List[Dict]:
        """
        Extract thông tin các môn học từ header
        Trả về list các dict chứa thông tin môn học và vị trí cột
        """
        courses = []
        
        # Đọc dòng môn học (row 3 trong file gốc)
        course_row = pd.read_excel(
            os.path.join(self.data_folder, 'KHMT. K19.xlsx'), 
            header=None, 
            nrows=4
        ).iloc[3]
        
        # Đọc dòng số tín chỉ (row 4 trong file gốc)
        credit_row = pd.read_excel(
            os.path.join(self.data_folder, 'KHMT. K19.xlsx'),
            header=None,
            nrows=5
        ).iloc[4]
        
        current_course = None
        course_start_col = None
        
        for col_idx, (course_val, credit_val) in enumerate(zip(course_row, credit_row)):
            if pd.notna(course_val) and isinstance(course_val, str) and '-' in course_val:
                # Lưu course trước đó nếu có
                if current_course:
                    courses.append({
                        'code': current_course['code'],
                        'name': current_course['name'],
                        'credits': current_course['credits'],
                        'start_col': course_start_col,
                        'end_col': col_idx - 1
                    })
                
                # Bắt đầu course mới
                course_code = self.parse_course_code(course_val)
                course_name = self.parse_course_name(course_val)
                credits = int(credit_val) if pd.notna(credit_val) and str(credit_val).isdigit() else 3
                
                current_course = {
                    'code': course_code,
                    'name': course_name,
                    'credits': credits
                }
                course_start_col = col_idx
        
        # Thêm course cuối cùng
        if current_course:
            courses.append({
                'code': current_course['code'],
                'name': current_course['name'],
                'credits': current_course['credits'],
                'start_col': course_start_col,
                'end_col': len(course_row) - 1
            })
        
        return courses

    def import_student_from_row(self, row: pd.Series, major: Major, cohort: Cohort) -> Optional[Student]:
        """Import một sinh viên từ row data"""
        try:
            student_code = str(row['Mã SV']).strip()
            full_name = str(row['Họ và tên']).strip()
            class_str = str(row['Lớp']).strip() if pd.notna(row.get('Lớp')) else None
            
            # Parse class code
            class_code = self.parse_class_code(class_str) if class_str else None
            
            # Parse ngày sinh
            dob = None
            if pd.notna(row.get('Ngày sinh')):
                if isinstance(row['Ngày sinh'], datetime):
                    dob = row['Ngày sinh'].date()
                else:
                    try:
                        dob = pd.to_datetime(row['Ngày sinh']).date()
                    except:
                        pass
            
            # Parse GPA
            gpa_10 = float(row['TBCHT H10']) if pd.notna(row.get('TBCHT H10')) else 0.0
            gpa_4 = self.convert_gpa_10_to_4(gpa_10)
            
            # Parse tín chỉ
            total_credits = int(row['Số.TC HT']) if pd.notna(row.get('Số.TC HT')) else 0
            
            # Parse học phần chưa đạt
            failed_courses = str(row.get('Học phần chưa đạt', '')).strip() if pd.notna(row.get('Học phần chưa đạt')) else None
            if failed_courses and failed_courses != 'nan':
                # Làm sạch text
                failed_courses = failed_courses.replace('\n', '; ')
            else:
                failed_courses = None
            
            # Parse trạng thái
            enrollment_status_map = {
                'Đang học': 'active',
                'Tốt nghiệp': 'graduated',
                'Bảo lưu': 'suspended',
                'Thôi học': 'dropped'
            }
            status_str = str(row.get('TT Học', 'Đang học')).strip()
            enrollment_status = enrollment_status_map.get(status_str, 'active')
            
            # Kiểm tra sinh viên đã tồn tại
            existing_student = self.db.query(Student).filter(
                Student.student_code == student_code
            ).first()
            
            if existing_student:
                logger.info(f"Student {student_code} already exists, updating...")
                existing_student.date_of_birth = dob
                existing_student.gpa_10 = gpa_10
                existing_student.gpa_4 = gpa_4
                existing_student.total_credits_earned = total_credits
                existing_student.enrollment_status = enrollment_status
                existing_student.failed_courses = failed_courses
                existing_student.cohort_id = cohort.id
                existing_student.major_id = major.id
                
                # Update user info
                if existing_student.user:
                    existing_student.user.full_name = full_name
                
                return existing_student
            
            # Tạo class admin nếu có
            class_admin_id = None
            if class_code:
                class_admin = self.get_or_create_class_admin(class_code, cohort, major)
                class_admin_id = class_admin.id
            
            # Get or create student role
            from app.models.user import Role
            student_role = self.db.query(Role).filter(Role.name == "student").first()
            if not student_role:
                student_role = Role(name="student", description="Student role")
                self.db.add(student_role)
                self.db.flush()
            
            # Tạo user mới với password mặc định
            from passlib.context import CryptContext
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
            default_password = pwd_context.hash("123456")  # Password mặc định
            
            user = User(
                email=f"{student_code}@test.dnu.edu",
                hashed_password=default_password,
                full_name=full_name,
                role_id=student_role.id,
                is_active=True
            )
            self.db.add(user)
            self.db.flush()
            
            # Tạo student mới
            student = Student(
                user_id=user.id,
                student_code=student_code,
                cohort_id=cohort.id,
                major_id=major.id,
                class_admin_id=class_admin_id,
                date_of_birth=dob,
                gpa_10=gpa_10,
                gpa_4=gpa_4,
                total_credits_earned=total_credits,
                enrollment_status=enrollment_status,
                failed_courses=failed_courses
            )
            self.db.add(student)
            self.db.flush()
            
            logger.info(f"Created student: {student_code} - {full_name}")
            return student
            
        except Exception as e:
            import traceback
            logger.error(f"Error importing student from row: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            logger.error(f"Row data: {row.to_dict()}")
            return None

    def import_file(self, filename: str, dry_run: bool = False):
        """
        Import dữ liệu từ một file Excel
        
        Args:
            filename: Tên file (VD: 'KHMT. K19.xlsx')
            dry_run: Nếu True, chỉ kiểm tra không commit vào DB
        """
        filepath = os.path.join(self.data_folder, filename)
        
        if not os.path.exists(filepath):
            logger.error(f"File not found: {filepath}")
            return
        
        logger.info(f"Processing file: {filename}")
        
        # Parse Excel file
        df = self.parse_excel_file(filepath)
        
        logger.info(f"Found {len(df)} rows in file")
        
        # Import từng sinh viên
        students_imported = 0
        students_failed = 0
        
        for idx, row in df.iterrows():
            # Skip rows không có mã sinh viên
            if pd.isna(row.get('Mã SV')):
                continue
            
            # Parse major và cohort từ cột Lớp
            class_str = str(row.get('Lớp', '')).strip()
            if not class_str or class_str == 'nan':
                logger.warning(f"Row {idx}: Missing class info, skipping")
                students_failed += 1
                continue
            
            # Parse major và cohort từ class_str (VD: "CNTT 17 - 01" -> CNTT, K17)
            match = re.match(r'([A-Z]+)\s+(\d+)\s*-\s*\d+', class_str)
            if not match:
                logger.warning(f"Row {idx}: Cannot parse class '{class_str}', skipping")
                students_failed += 1
                continue
            
            major_code = match.group(1)
            cohort_year = match.group(2)
            cohort_code = f"K{cohort_year}"
            
            # Get or create major và cohort
            major = self.get_or_create_major(major_code)
            cohort = self.get_or_create_cohort(cohort_code)
            
            student = self.import_student_from_row(row, major, cohort)
            if student:
                students_imported += 1
            else:
                students_failed += 1
        
        if not dry_run:
            self.db.commit()
            logger.info(f"✓ Committed changes to database")
        else:
            self.db.rollback()
            logger.info(f"✓ Dry run completed, no changes committed")
        
        logger.info(f"Summary: {students_imported} imported, {students_failed} failed")
    
    def import_all_files(self, dry_run: bool = False):
        """Import tất cả các file Excel trong folder"""
        files = [f for f in os.listdir(self.data_folder) if f.endswith('.xlsx')]
        
        logger.info(f"Found {len(files)} Excel files")
        
        for filename in sorted(files):
            try:
                self.import_file(filename, dry_run=dry_run)
            except Exception as e:
                logger.error(f"Error processing {filename}: {e}")
                self.db.rollback()
                continue
        
        logger.info("✓ All files processed")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Import student data from Excel files')
    parser.add_argument('--data-folder', type=str, 
                       default=r'C:\Users\vieth\Desktop\NCKH2026\data',
                       help='Path to folder containing Excel files')
    parser.add_argument('--file', type=str, help='Import specific file only')
    parser.add_argument('--dry-run', action='store_true', 
                       help='Run without committing to database')
    
    args = parser.parse_args()
    
    importer = StudentDataImporter(args.data_folder)
    
    try:
        if args.file:
            importer.import_file(args.file, dry_run=args.dry_run)
        else:
            importer.import_all_files(dry_run=args.dry_run)
    finally:
        importer.close()


if __name__ == '__main__':
    main()
