from datetime import datetime, date, timedelta
from app.database import engine, SessionLocal, Base
from app.models.user import User, Role
from app.models.academic import (
    Cohort, Major, CohortMajor, Course, CoursePrerequisite,
    Curriculum, Term, ClassAdmin, CourseSection
)
from app.models.student import Student, Enrollment, Grade, Attendance
from app.models.lecturer import Lecturer
from app.models.finance import StudentFinanceSummary, FinanceTransaction
from app.models.document import Document, DocumentTag
from app.models.advising import AdvisingSession, Notification
from app.services.auth import get_password_hash

def init_database():
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Check if already initialized
        if db.query(Role).count() > 0:
            print("Database already initialized. Skipping...")
            return
        
        print("Initializing database with mock data...")
        
        # ============ ROLES ============
        roles = [
            Role(id=1, name="admin", description="Quản trị viên hệ thống"),
            Role(id=2, name="staff", description="Cán bộ giáo vụ/phòng đào tạo"),
            Role(id=3, name="lecturer", description="Giảng viên"),
            Role(id=4, name="advisor", description="Cố vấn học tập"),
            Role(id=5, name="student", description="Sinh viên"),
        ]
        db.add_all(roles)
        db.commit()
        print("✓ Created roles")
        
        # ============ COHORTS ============
        cohorts = [
            Cohort(id=1, code="K16", name="Khóa 16", start_year=2016, total_credits=139),
            Cohort(id=2, code="K17", name="Khóa 17", start_year=2017, total_credits=165),
            Cohort(id=3, code="K18", name="Khóa 18", start_year=2018, total_credits=166),
            Cohort(id=4, code="K19", name="Khóa 19", start_year=2019, total_credits=166),
        ]
        db.add_all(cohorts)
        db.commit()
        print("✓ Created cohorts")
        
        # ============ MAJORS ============
        majors = [
            Major(id=1, code="CNTT", name="Công nghệ thông tin", description="Ngành Công nghệ thông tin"),
            Major(id=2, code="HTTT", name="Hệ thống thông tin", description="Ngành Hệ thống thông tin"),
            Major(id=3, code="KHMT", name="Khoa học máy tính", description="Ngành Khoa học máy tính"),
            Major(id=4, code="KTPM", name="Kỹ thuật phần mềm", description="Ngành Kỹ thuật phần mềm"),
            Major(id=5, code="IOT", name="Hệ thống nhúng và IoT", description="Ngành Hệ thống nhúng và IoT"),
        ]
        db.add_all(majors)
        db.commit()
        print("✓ Created majors")
        
        # ============ COHORT-MAJORS ============
        cohort_majors = [
            CohortMajor(id=1, cohort_id=1, major_id=1, total_credits=139),  # K16-CNTT
            CohortMajor(id=2, cohort_id=2, major_id=1, total_credits=165),  # K17-CNTT
            CohortMajor(id=3, cohort_id=2, major_id=5, total_credits=125),  # K17-IOT
            CohortMajor(id=4, cohort_id=3, major_id=1, total_credits=166),  # K18-CNTT
            CohortMajor(id=5, cohort_id=3, major_id=2, total_credits=141),  # K18-HTTT
            CohortMajor(id=6, cohort_id=3, major_id=3, total_credits=139),  # K18-KHMT
            CohortMajor(id=7, cohort_id=4, major_id=1, total_credits=166),  # K19-CNTT
            CohortMajor(id=8, cohort_id=4, major_id=2, total_credits=141),  # K19-HTTT
            CohortMajor(id=9, cohort_id=4, major_id=3, total_credits=139),  # K19-KHMT
        ]
        db.add_all(cohort_majors)
        db.commit()
        print("✓ Created cohort-majors")
        
        # ============ COURSES ============
        courses = [
            Course(id=1, code="INT1001", name="Nhập môn lập trình", credits=3, theory_periods=30, practice_periods=15),
            Course(id=2, code="INT1002", name="Cấu trúc dữ liệu và giải thuật", credits=3, theory_periods=30, practice_periods=15),
            Course(id=3, code="INT1003", name="Cơ sở dữ liệu", credits=3, theory_periods=30, practice_periods=15),
            Course(id=4, code="INT1004", name="Lập trình hướng đối tượng", credits=3, theory_periods=30, practice_periods=15),
            Course(id=5, code="INT1005", name="Mạng máy tính", credits=3, theory_periods=30, practice_periods=15),
            Course(id=6, code="INT1006", name="Hệ điều hành", credits=3, theory_periods=30, practice_periods=15),
            Course(id=7, code="INT1007", name="Phát triển ứng dụng web", credits=3, theory_periods=15, practice_periods=30),
            Course(id=8, code="INT1008", name="Trí tuệ nhân tạo", credits=3, theory_periods=30, practice_periods=15),
            Course(id=9, code="INT1009", name="Machine Learning", credits=3, theory_periods=30, practice_periods=15),
            Course(id=10, code="INT1010", name="Đồ án tốt nghiệp", credits=10, theory_periods=0, practice_periods=150),
            Course(id=11, code="INT1011", name="Cơ sở toán học cho CNTT", credits=3, theory_periods=30, practice_periods=15),
            Course(id=12, code="INT1012", name="Toán rời rạc", credits=3, theory_periods=30, practice_periods=15),
            Course(id=13, code="ENG1001", name="Tiếng Anh 1", credits=3, theory_periods=30, practice_periods=15),
            Course(id=14, code="SKL1001", name="Kỹ năng mềm", credits=2, theory_periods=30, practice_periods=0),
        ]
        db.add_all(courses)
        db.commit()
        print("✓ Created courses")
        
        # ============ COURSE PREREQUISITES ============
        prerequisites = [
            CoursePrerequisite(course_id=2, prerequisite_id=1),  # CTDL yêu cầu Nhập môn LT
            CoursePrerequisite(course_id=4, prerequisite_id=1),  # OOP yêu cầu Nhập môn LT
            CoursePrerequisite(course_id=9, prerequisite_id=8),  # ML yêu cầu AI
        ]
        db.add_all(prerequisites)
        db.commit()
        print("✓ Created prerequisites")
        
        # ============ TERMS ============
        terms = [
            Term(id=1, code="2024-1", name="Học kỳ 1 năm 2024-2025", academic_year="2024-2025", semester=1,
                 start_date=datetime(2024, 9, 1), end_date=datetime(2024, 12, 31), is_current=True),
            Term(id=2, code="2024-2", name="Học kỳ 2 năm 2024-2025", academic_year="2024-2025", semester=2,
                 start_date=datetime(2025, 1, 1), end_date=datetime(2025, 5, 31), is_current=False),
            Term(id=3, code="2023-3", name="Học kỳ hè 2023-2024", academic_year="2023-2024", semester=3,
                 start_date=datetime(2024, 6, 1), end_date=datetime(2024, 8, 31), is_current=False),
        ]
        db.add_all(terms)
        db.commit()
        print("✓ Created terms")
        
        # ============ CURRICULUM (K19-CNTT) ============
        curriculum = [
            Curriculum(cohort_major_id=1, course_id=1, semester=1, is_required=True),
            Curriculum(cohort_major_id=1, course_id=2, semester=2, is_required=True),
            Curriculum(cohort_major_id=1, course_id=3, semester=2, is_required=True),
            Curriculum(cohort_major_id=1, course_id=4, semester=3, is_required=True),
            Curriculum(cohort_major_id=1, course_id=5, semester=3, is_required=True),
            Curriculum(cohort_major_id=1, course_id=6, semester=4, is_required=True),
            Curriculum(cohort_major_id=1, course_id=7, semester=5, is_required=True),
            Curriculum(cohort_major_id=1, course_id=8, semester=6, is_required=True),
            Curriculum(cohort_major_id=1, course_id=9, semester=7, is_required=False),
            Curriculum(cohort_major_id=1, course_id=10, semester=8, is_required=True),
        ]
        db.add_all(curriculum)
        db.commit()
        print("✓ Created curriculum")
        
        # ============ TEST USERS ============
        # Password for all test accounts: "password123"
        hashed_pw = get_password_hash("password123")
        
        users = [
            # Admin
            User(id=1, email="admin@university.edu.vn", hashed_password=hashed_pw,
                 full_name="Nguyễn Văn Admin", phone="0901234567", role_id=1),
            # Staff
            User(id=2, email="staff@university.edu.vn", hashed_password=hashed_pw,
                 full_name="Trần Thị Giáo Vụ", phone="0902345678", role_id=2),
            # Lecturer
            User(id=3, email="lecturer@university.edu.vn", hashed_password=hashed_pw,
                 full_name="TS. Lê Văn Giảng", phone="0903456789", role_id=3),
            # Advisor (also a lecturer)
            User(id=4, email="advisor@university.edu.vn", hashed_password=hashed_pw,
                 full_name="ThS. Phạm Thị Cố Vấn", phone="0904567890", role_id=4),
            # Student
            User(id=5, email="student@university.edu.vn", hashed_password=hashed_pw,
                 full_name="Nguyễn Văn Sinh Viên", phone="0905678901", role_id=5),
        ]
        db.add_all(users)
        db.commit()
        print("✓ Created test users")
        
        # ============ LECTURERS ============
        lecturers = [
            Lecturer(id=1, user_id=3, lecturer_code="GV001", department="Khoa CNTT",
                     title="Tiến sĩ", specialization="Trí tuệ nhân tạo", is_advisor=False),
            Lecturer(id=2, user_id=4, lecturer_code="GV002", department="Khoa CNTT",
                     title="Thạc sĩ", specialization="Kỹ thuật phần mềm", is_advisor=True),
        ]
        db.add_all(lecturers)
        db.commit()
        print("✓ Created lecturers")
        
        # ============ CLASS ADMIN ============
        class_admins = [
            ClassAdmin(id=1, code="D19CNTT1", name="Lớp D19CNTT1", cohort_id=4, major_id=1, advisor_id=2),
            ClassAdmin(id=2, code="D19CNTT2", name="Lớp D19CNTT2", cohort_id=4, major_id=1, advisor_id=2),
        ]
        db.add_all(class_admins)
        db.commit()
        print("✓ Created class admins")
        
        # ============ STUDENTS ============
        students = [
            Student(id=1, user_id=5, student_code="SV19001", cohort_id=4, major_id=1, class_admin_id=1,
                    date_of_birth=date(2001, 5, 15), gender="Nam", citizen_id="012345678901",
                    nationality="Việt Nam", ethnicity="Kinh", address="Hà Nội",
                    current_semester=6, total_credits_earned=90, gpa_10=7.5, gpa_4=3.0,
                    academic_status="normal", enrollment_status="active"),
        ]
        db.add_all(students)
        db.commit()
        print("✓ Created students")
        
        # ============ COURSE SECTIONS ============
        sections = [
            CourseSection(id=1, code="INT1007-01", course_id=7, term_id=1, lecturer_id=1,
                          max_students=50, current_students=1, room="A101",
                          day_of_week=0, start_period=1, end_period=5, shift="morning", status="open"),
            CourseSection(id=2, code="INT1008-01", course_id=8, term_id=1, lecturer_id=1,
                          max_students=50, current_students=1, room="A102",
                          day_of_week=2, start_period=1, end_period=5, shift="morning", status="open"),
            CourseSection(id=3, code="INT1001-02", course_id=1, term_id=2, lecturer_id=1,
                          max_students=50, current_students=0, room="A103",
                          day_of_week=1, start_period=1, end_period=5, shift="morning", status="open"),
            CourseSection(id=4, code="INT1011-01", course_id=11, term_id=2, lecturer_id=2,
                          max_students=50, current_students=0, room="A104",
                          day_of_week=1, start_period=6, end_period=10, shift="afternoon", status="open"),
            CourseSection(id=5, code="INT1012-01", course_id=12, term_id=2, lecturer_id=1,
                          max_students=50, current_students=0, room="A105",
                          day_of_week=2, start_period=1, end_period=5, shift="morning", status="open"),
            CourseSection(id=6, code="ENG1001-01", course_id=13, term_id=2, lecturer_id=2,
                          max_students=50, current_students=0, room="A106",
                          day_of_week=3, start_period=1, end_period=5, shift="morning", status="open"),
            CourseSection(id=7, code="SKL1001-01", course_id=14, term_id=2, lecturer_id=2,
                          max_students=50, current_students=0, room="A107",
                          day_of_week=4, start_period=6, end_period=10, shift="afternoon", status="open"),
        ]
        db.add_all(sections)
        db.commit()
        print("✓ Created course sections")
        
        # ============ ENROLLMENTS ============
        enrollments = [
            Enrollment(id=1, student_id=1, section_id=1, status="enrolled"),
            Enrollment(id=2, student_id=1, section_id=2, status="enrolled"),
        ]
        db.add_all(enrollments)
        db.commit()
        print("✓ Created enrollments")
        
        # ============ GRADES (for past courses) ============
        # Note: These are for demonstration, linking to hypothetical past enrollments
        
        # ============ FINANCE ============
        finance = [
            StudentFinanceSummary(id=1, student_id=1, term_id=1,
                                  tuition_fee=15000000, discount=0, paid_amount=10000000, debt_amount=5000000,
                                  payment_deadline=datetime(2024, 10, 15), status="partial"),
        ]
        db.add_all(finance)
        db.commit()
        
        transactions = [
            FinanceTransaction(summary_id=1, amount=10000000, transaction_type="payment",
                               payment_method="bank_transfer", reference_code="TXN001",
                               note="Đợt 1", transaction_date=datetime(2024, 9, 5)),
        ]
        db.add_all(transactions)
        db.commit()
        print("✓ Created finance data")
        
        # ============ DOCUMENTS ============
        documents = [
            Document(id=1, title="Quy chế đào tạo tín chỉ", description="Quy chế đào tạo theo hệ thống tín chỉ",
                     category="regulation", is_public=True, uploaded_by=2),
            Document(id=2, title="Giáo trình Nhập môn lập trình", description="Giáo trình môn học",
                     category="textbook", course_id=1, is_public=True, uploaded_by=3),
        ]
        db.add_all(documents)
        db.commit()
        
        doc_tags = [
            DocumentTag(document_id=1, tag="quy chế"),
            DocumentTag(document_id=1, tag="tín chỉ"),
            DocumentTag(document_id=2, tag="lập trình"),
        ]
        db.add_all(doc_tags)
        db.commit()
        print("✓ Created documents")
        
        # ============ NOTIFICATIONS ============
        notifications = [
            Notification(sender_id=2, recipient_id=5, title="Nhắc nhở đóng học phí",
                         content="Bạn còn nợ 5,000,000 VNĐ học phí kỳ 1. Hạn đóng: 15/10/2024",
                         notification_type="reminder"),
            Notification(sender_id=None, recipient_id=5, title="Đăng ký học phần thành công",
                         content="Bạn đã đăng ký thành công môn Phát triển ứng dụng web (INT1007-01)",
                         notification_type="system"),
        ]
        db.add_all(notifications)
        db.commit()
        print("✓ Created notifications")
        
        print("\n" + "="*50)
        print("Database initialized successfully!")
        print("="*50)
        print("\nTest Accounts (password: password123):")
        print("-" * 50)
        print("| Role     | Email                        |")
        print("-" * 50)
        print("| Admin    | admin@university.edu.vn      |")
        print("| Staff    | staff@university.edu.vn      |")
        print("| Lecturer | lecturer@university.edu.vn   |")
        print("| Advisor  | advisor@university.edu.vn    |")
        print("| Student  | student@university.edu.vn    |")
        print("-" * 50)
        print("\nRun the server: uvicorn main:app --reload")
        print("API Docs: http://localhost:8000/docs")
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    init_database()
