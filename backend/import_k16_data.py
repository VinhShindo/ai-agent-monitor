"""
import_k16_data.py - Import dữ liệu thật từ Khóa 16

Script này import dữ liệu sinh viên và điểm số từ các file JSON (ky_0.json đến ky_9.json)
vào database production.

Usage:
    python import_k16_data.py                    # Import tất cả
    python import_k16_data.py --semester 4       # Import chỉ kỳ 4
    python import_k16_data.py --dry-run          # Xem trước không lưu DB
    
Dữ liệu:
    - data_fm_K16/json_output/ky_0.json đến ky_9.json
    - Mỗi file chứa danh sách sinh viên với điểm các môn học
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
import bcrypt

from app.database import SessionLocal, Base, engine
from app.models.user import User, Role
from app.models.student import Student, Enrollment, Grade
from app.models.academic import Cohort, Major, Course, CourseSection, Term, ClassAdmin
from app.models.lecturer import Lecturer


# ===================== CONFIG =====================
DATA_DIR = Path(__file__).parent.parent / "data_fm_K16" / "json_output"
COHORT_CODE = "K16"
COHORT_START_YEAR = 2020
MAJOR_CODE = "CNTT"
MAJOR_NAME = "Công Nghệ Thông Tin"
DEFAULT_LECTURER_EMAIL = "gv.default@test.dnu.edu.vn"


# ===================== UTILS =====================
def get_password_hash(password: str) -> str:
    """Hash password using bcrypt"""
    encoded = password.encode("utf-8")
    if len(encoded) > 72:
        encoded = encoded[:72]
    hashed = bcrypt.hashpw(encoded, bcrypt.gensalt())
    return hashed.decode("utf-8")
def parse_date(date_str: str) -> datetime:
    """Parse date từ format DD/MM/YYYY"""
    try:
        return datetime.strptime(date_str, "%d/%m/%Y")
    except:
        return None


def normalize_course_name(name: str) -> str:
    """Chuẩn hóa tên môn học"""
    return name.strip()


def generate_course_code(course_name: str, idx: int) -> str:
    """Tạo mã môn học từ tên"""
    # Lấy chữ cái đầu của các từ
    words = course_name.split()
    code = "".join([w[0].upper() for w in words[:3]])
    return f"{code}{idx:03d}"


def calculate_gpa(grades_data: List[dict]) -> tuple[float, float, int]:
    """
    Tính GPA từ danh sách điểm
    Returns: (gpa_10, gpa_4, total_credits)
    """
    total_weighted_10 = 0.0
    total_weighted_4 = 0.0
    total_credits = 0
    
    for g in grades_data:
        try:
            score_10 = float(g.get("diem_he_10", 0))
            score_4 = float(g.get("diem_he_4", 0))
            credits = float(g.get("so_tin_chi", 0))
            
            total_weighted_10 += score_10 * credits
            total_weighted_4 += score_4 * credits
            total_credits += credits
        except:
            continue
    
    gpa_10 = round(total_weighted_10 / total_credits, 2) if total_credits > 0 else 0.0
    gpa_4 = round(total_weighted_4 / total_credits, 2) if total_credits > 0 else 0.0
    
    return gpa_10, gpa_4, int(total_credits)


# ===================== IMPORT FUNCTIONS =====================
def ensure_prerequisites(db: Session) -> Dict:
    """Đảm bảo có các dữ liệu cơ bản cần thiết"""
    print("📋 Kiểm tra dữ liệu tiên quyết...")
    
    result = {}
    
    # 1. Role student
    role = db.query(Role).filter(Role.name == "student").first()
    if not role:
        role = Role(id=5, name="student", description="Sinh viên")
        db.add(role)
        db.commit()
        print("  ✓ Tạo role 'student'")
    result['student_role'] = role
    
    # 2. Cohort K16
    cohort = db.query(Cohort).filter(Cohort.code == COHORT_CODE).first()
    if not cohort:
        cohort = Cohort(
            code=COHORT_CODE,
            name=f"Khóa {COHORT_CODE[1:]}",
            start_year=COHORT_START_YEAR,
            total_credits=166,
            is_active=True
        )
        db.add(cohort)
        db.commit()
        print(f"  ✓ Tạo cohort '{COHORT_CODE}'")
    result['cohort'] = cohort
    
    # 3. Major CNTT
    major = db.query(Major).filter(Major.code == MAJOR_CODE).first()
    if not major:
        major = Major(
            code=MAJOR_CODE,
            name=MAJOR_NAME,
            description="Ngành Công Nghệ Thông Tin",
            is_active=True
        )
        db.add(major)
        db.commit()
        print(f"  ✓ Tạo major '{MAJOR_CODE}'")
    result['major'] = major
    
    # 4. Default lecturer (cho các CourseSection)
    lecturer_user = db.query(User).filter(User.email == DEFAULT_LECTURER_EMAIL).first()
    if not lecturer_user:
        lecturer_user = User(
            email=DEFAULT_LECTURER_EMAIL,
            full_name="Giảng Viên Mặc Định",
            hashed_password=get_password_hash("password123"),
            role_id=3,  # lecturer role
            is_active=True
        )
        db.add(lecturer_user)
        db.commit()
        
        lecturer = Lecturer(
            user_id=lecturer_user.id,
            lecturer_code="GV000",
            department="Khoa CNTT",
            title="Giảng viên"
        )
        db.add(lecturer)
        db.commit()
        print("  ✓ Tạo giảng viên mặc định")
    else:
        lecturer = db.query(Lecturer).filter(Lecturer.user_id == lecturer_user.id).first()
    
    result['default_lecturer'] = lecturer
    
    # 5. Advisor cho K16-CNTT (role advisor)
    advisor_user = db.query(User).filter(User.email == "cvht.k16cntt@test.dnu.edu.vn").first()
    if not advisor_user:
        advisor_user = User(
            email="cvht.k16cntt@test.dnu.edu.vn",
            full_name="Nguyễn Thị Lan Hương",
            hashed_password=get_password_hash("password123"),
            role_id=4,  # advisor role
            is_active=True
        )
        db.add(advisor_user)
        db.commit()
        
        advisor = Lecturer(
            user_id=advisor_user.id,
            lecturer_code="CVHT_K16_01",
            department="Khoa CNTT",
            title="Cố vấn học tập",
            is_advisor=True
        )
        db.add(advisor)
        db.commit()
        print("  ✓ Tạo cố vấn học tập K16-CNTT")
    else:
        advisor = db.query(Lecturer).filter(Lecturer.user_id == advisor_user.id).first()
    
    result['advisor'] = advisor
    
    # 6. ClassAdmin cho K16-CNTT
    class_admin = db.query(ClassAdmin).filter(
        ClassAdmin.cohort_id == cohort.id,
        ClassAdmin.major_id == major.id
    ).first()
    
    if not class_admin:
        class_admin = ClassAdmin(
            code="D16CNTT01",
            name=f"Lớp {COHORT_CODE}-{MAJOR_CODE}-01",
            cohort_id=cohort.id,
            major_id=major.id,
            advisor_id=advisor.id
        )
        db.add(class_admin)
        db.commit()
        print(f"  ✓ Tạo lớp hành chính '{class_admin.code}'")
    
    result['class_admin'] = class_admin
    
    print("✅ Dữ liệu tiên quyết đã sẵn sàng\n")
    return result


_HASHED_DEFAULT_PW: Optional[str] = None

def get_cached_password_hash() -> str:
    """Hash password một lần và cache lại để tránh bcrypt chậm trong vòng lặp"""
    global _HASHED_DEFAULT_PW
    if _HASHED_DEFAULT_PW is None:
        _HASHED_DEFAULT_PW = get_password_hash("password123")
    return _HASHED_DEFAULT_PW


def import_semester_data(
    db: Session,
    semester_num: int,
    prerequisites: Dict,
    dry_run: bool = False
) -> Dict:
    """
    Import dữ liệu 1 kỳ học
    
    Args:
        semester_num: Số kỳ (0-9)
        prerequisites: Dict chứa cohort, major, lecturer
        dry_run: Nếu True, chỉ xem trước không lưu DB
    
    Returns:
        Dict chứa thống kê import
    """
    json_file = DATA_DIR / f"ky_{semester_num}.json"
    
    if not json_file.exists():
        print(f"⚠️  File không tồn tại: {json_file}")
        return {"error": "file_not_found"}
    
    print(f"📂 Đang đọc: {json_file.name}")
    
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    stats = {
        "semester": semester_num,
        "total_students": len(data),
        "students_created": 0,
        "students_updated": 0,
        "courses_created": 0,
        "sections_created": 0,
        "grades_created": 0,
        "errors": []
    }
    
    cohort = prerequisites['cohort']
    major = prerequisites['major']
    lecturer = prerequisites['default_lecturer']
    student_role = prerequisites['student_role']
    
    # Tạo Term cho kỳ này nếu chưa có
    # Term không gắn với cohort cụ thể, dùng academic_year và semester type
    year_offset = semester_num // 3
    semester_type = (semester_num % 3) + 1  # 1, 2, 3 (HK1, HK2, HK3)
    academic_year_start = COHORT_START_YEAR + year_offset
    term_code = f"{academic_year_start}-{semester_type}"
    
    term = db.query(Term).filter(Term.code == term_code).first()
    
    if not term:
        academic_year_str = f"{academic_year_start}-{academic_year_start + 1}"
        
        term = Term(
            code=term_code,
            name=f"HK{semester_type} năm học {academic_year_str}",
            academic_year=academic_year_str,
            semester=semester_type,
            start_date=datetime(academic_year_start, [9, 2, 6][semester_type-1], 1),
            end_date=datetime(academic_year_start + (1 if semester_type >= 2 else 0), [12, 5, 8][semester_type-1], 31)
        )
        if not dry_run:
            db.add(term)
            db.commit()
        print(f"  ✓ Tạo kỳ học: {term.name}")
    
    # Course cache để tránh tạo trùng
    course_cache = {}
    section_cache = {}
    
    total_students = len(data)
    print(f"  📊 Tổng số sinh viên: {total_students}")
    
    for idx, student_data in enumerate(data, 1):
        ma_sv = student_data.get("ma_sv")
        ho_ten = student_data.get("ho_ten")
        lop = student_data.get("lop", "")
        ngay_sinh = student_data.get("ngay_sinh")
        
        if not ma_sv or not ho_ten:
            stats["errors"].append(f"Thiếu mã SV hoặc họ tên: {student_data}")
            continue
        
        # Progress indicator mỗi 10 sinh viên
        if idx % 10 == 0:
            print(f"  ⏳ Đã xử lý: {idx}/{total_students} sinh viên...")
        
        # 1. Tìm hoặc tạo Student
        student = db.query(Student).filter(Student.student_code == ma_sv).first()
        
        if not student:
            # Tạo User trước
            user = User(
                email=f"{ma_sv}@test.dnu.edu.vn",
                full_name=ho_ten,
                hashed_password=get_cached_password_hash(),
                role_id=student_role.id,
                is_active=True
            )
            if not dry_run:
                db.add(user)
                db.flush()  # Flush để có user.id
            
            # Tạo Student
            student = Student(
                user_id=user.id if not dry_run else 0,
                student_code=ma_sv,
                cohort_id=cohort.id,
                major_id=major.id,
                class_admin_id=prerequisites['class_admin'].id,
                date_of_birth=parse_date(ngay_sinh) if ngay_sinh else None,
                gender="Nam" if any(x in ho_ten for x in ["Văn", "Đức", "Minh", "Tuấn", "Hoàng"]) else "Nữ",
                current_semester=semester_num,
                enrollment_status="active"
            )
            if not dry_run:
                db.add(student)
                db.flush()  # Flush để có student.id
            
            stats["students_created"] += 1
        else:
            # Cập nhật current_semester nếu lớn hơn
            if student.current_semester < semester_num:
                student.current_semester = semester_num
            stats["students_updated"] += 1
        
        # 2. Xử lý kết quả học tập
        ket_qua = student_data.get("ket_qua_hoc_tap", [])
        if not ket_qua:
            continue
        
        for kq_ky in ket_qua:
            ky = kq_ky.get("ky")
            if ky != semester_num:
                continue  # Chỉ import kỳ hiện tại
            
            mon_hoc_list = kq_ky.get("mon_hoc", [])
            
            for mon in mon_hoc_list:
                ten_mon = normalize_course_name(mon.get("ten_mon", ""))
                diem_he_10 = mon.get("diem_he_10", "")
                diem_he_4 = mon.get("diem_he_4", "")
                diem_chu = mon.get("diem_chu", "")
                so_tin_chi = mon.get("so_tin_chi", "")
                
                if not ten_mon:
                    continue
                
                # 3. Tìm hoặc tạo Course
                if ten_mon not in course_cache:
                    course = db.query(Course).filter(Course.name == ten_mon).first()
                    
                    if not course:
                        try:
                            credits = int(float(so_tin_chi))
                        except:
                            credits = 3  # Default
                        
                        course_code = generate_course_code(ten_mon, db.query(Course).count() + 1)
                        
                        course = Course(
                            code=course_code,
                            name=ten_mon,
                            credits=credits,
                            theory_periods=credits * 15,
                            is_active=True
                        )
                        if not dry_run:
                            db.add(course)
                            db.flush()  # Flush để có course.id
                        
                        stats["courses_created"] += 1
                    
                    course_cache[ten_mon] = course
                else:
                    course = course_cache[ten_mon]
                
                # 4. Tìm hoặc tạo CourseSection
                section_key = f"{ten_mon}_{semester_num}"
                if section_key not in section_cache:
                    section = db.query(CourseSection).filter(
                        CourseSection.course_id == course.id,
                        CourseSection.term_id == term.id
                    ).first()
                    
                    if not section:
                        section = CourseSection(
                            course_id=course.id,
                            term_id=term.id,
                            code=f"{course.code}_01",
                            lecturer_id=lecturer.id if lecturer else None,
                            max_students=60,
                            current_students=0
                        )
                        if not dry_run:
                            db.add(section)
                            db.flush()  # Flush để có section.id
                        
                        stats["sections_created"] += 1
                    
                    section_cache[section_key] = section
                else:
                    section = section_cache[section_key]
                
                # 5. Tạo Enrollment
                enrollment = db.query(Enrollment).filter(
                    Enrollment.student_id == student.id,
                    Enrollment.section_id == section.id
                ).first()
                
                if not enrollment:
                    enrollment = Enrollment(
                        student_id=student.id,
                        section_id=section.id,
                        enrolled_at=term.start_date,
                        status="completed"
                    )
                    if not dry_run:
                        db.add(enrollment)
                        db.flush()  # Flush để có enrollment.id
                
                # 6. Tạo hoặc cập nhật Grade
                grade = db.query(Grade).filter(Grade.enrollment_id == enrollment.id).first()
                
                try:
                    score_10 = float(diem_he_10) if diem_he_10 else None
                    score_4 = float(diem_he_4) if diem_he_4 else None
                except:
                    score_10 = None
                    score_4 = None
                
                is_passed = score_10 >= 4.0 if score_10 else False
                
                if not grade:
                    grade = Grade(
                        student_id=student.id,
                        enrollment_id=enrollment.id,
                        total_score_10=score_10,
                        total_score_4=score_4,
                        letter_grade=diem_chu,
                        is_passed=is_passed
                    )
                    if not dry_run:
                        db.add(grade)
                    
                    stats["grades_created"] += 1
                else:
                    # Cập nhật nếu điểm khác
                    if grade.total_score_10 != score_10 or grade.total_score_4 != score_4:
                        grade.total_score_10 = score_10
                        grade.total_score_4 = score_4
                        grade.letter_grade = diem_chu
                        grade.is_passed = is_passed
        
        # Commit sau khi xử lý xong 1 sinh viên (thay vì commit từng record)
        if not dry_run:
            db.commit()
    
    # Cập nhật GPA cho tất cả sinh viên
    if not dry_run:
        print("  🔄 Đang tính toán GPA...")
        
        # Lấy danh sách mã SV để query
        student_codes = [sd.get("ma_sv") for sd in data if sd.get("ma_sv")]
        
        # Query 1 lần tất cả students cần cập nhật
        students = db.query(Student).filter(
            Student.student_code.in_(student_codes)
        ).all()
        
        # Tạo dictionary để lookup nhanh
        student_dict = {s.student_code: s for s in students}
        
        # Query 1 lần tất cả grades với eager loading
        all_grades = db.query(Grade).join(Enrollment).options(
            joinedload(Grade.enrollment).joinedload(Enrollment.section).joinedload(CourseSection.course)
        ).filter(
            Enrollment.student_id.in_([s.id for s in students])
        ).all()
        
        # Group grades theo student_id
        grades_by_student = {}
        for g in all_grades:
            student_id = g.enrollment.student_id
            if student_id not in grades_by_student:
                grades_by_student[student_id] = []
            grades_by_student[student_id].append(g)
        
        # Tính GPA cho từng sinh viên
        for student in students:
            student_grades = grades_by_student.get(student.id, [])
            
            if student_grades:
                grades_data = []
                for g in student_grades:
                    course = g.enrollment.section.course
                    if g.total_score_10 and course:
                        grades_data.append({
                            "diem_he_10": str(g.total_score_10),
                            "diem_he_4": str(g.total_score_4 if g.total_score_4 else 0),
                            "so_tin_chi": str(course.credits)
                        })
                
                gpa_10, gpa_4, total_credits = calculate_gpa(grades_data)
                
                student.gpa_10 = gpa_10
                student.gpa_4 = gpa_4
                student.total_credits_earned = total_credits
        
        # Commit 1 lần cho tất cả
        db.commit()
        print(f"  ✅ Đã cập nhật GPA cho {len(students)} sinh viên")
    
    print(f"✅ Hoàn thành kỳ {semester_num}: {stats['students_created']} SV mới, "
          f"{stats['grades_created']} điểm mới\n")
    
    return stats


def import_all_semesters(db: Session, dry_run: bool = False) -> Dict:
    """Import toàn bộ dữ liệu từ kỳ 0 đến kỳ 9"""
    prerequisites = ensure_prerequisites(db)
    
    all_stats = {
        "total_students": 0,
        "total_grades": 0,
        "total_courses": 0,
        "semesters": []
    }
    
    for semester in range(10):  # 0 to 9
        stats = import_semester_data(db, semester, prerequisites, dry_run)
        
        if "error" not in stats:
            all_stats["total_students"] += stats.get("students_created", 0)
            all_stats["total_grades"] += stats.get("grades_created", 0)
            all_stats["total_courses"] += stats.get("courses_created", 0)
            all_stats["semesters"].append(stats)
    
    return all_stats


# ===================== CLI =====================
def parse_args():
    parser = argparse.ArgumentParser(
        description="Import dữ liệu thật Khóa 16 vào database"
    )
    parser.add_argument(
        "--semester", "-s",
        type=int,
        choices=range(10),
        help="Import chỉ 1 kỳ cụ thể (0-9)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ xem trước, không lưu vào database"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    
    print("=" * 70)
    print("🎓 IMPORT DỮ LIỆU KHÓA 16 - CNTT")
    print("=" * 70)
    
    if args.dry_run:
        print("⚠️  DRY RUN MODE - Không lưu vào database\n")
    
    db = SessionLocal()
    
    try:
        if args.semester is not None:
            # Import 1 kỳ
            prerequisites = ensure_prerequisites(db)
            stats = import_semester_data(db, args.semester, prerequisites, args.dry_run)
            
            print("\n" + "=" * 70)
            print("📊 THỐNG KÊ IMPORT")
            print("=" * 70)
            print(f"Kỳ học:         {stats['semester']}")
            print(f"Sinh viên mới:  {stats.get('students_created', 0)}")
            print(f"Sinh viên cập nhật: {stats.get('students_updated', 0)}")
            print(f"Môn học mới:    {stats.get('courses_created', 0)}")
            print(f"Lớp học mới:    {stats.get('sections_created', 0)}")
            print(f"Điểm số mới:    {stats.get('grades_created', 0)}")
            
            if stats.get('errors'):
                print(f"\n⚠️  Lỗi: {len(stats['errors'])}")
                for err in stats['errors'][:5]:
                    print(f"  - {err}")
        else:
            # Import tất cả
            all_stats = import_all_semesters(db, args.dry_run)
            
            print("\n" + "=" * 70)
            print("📊 TỔNG KẾT IMPORT")
            print("=" * 70)
            print(f"Tổng sinh viên mới:  {all_stats['total_students']}")
            print(f"Tổng môn học mới:    {all_stats['total_courses']}")
            print(f"Tổng điểm số mới:    {all_stats['total_grades']}")
            print(f"Số kỳ đã import:     {len(all_stats['semesters'])}")
        
        print("\n✅ HOÀN TẤT!")
        
    except Exception as e:
        print(f"\n❌ LỖI: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
