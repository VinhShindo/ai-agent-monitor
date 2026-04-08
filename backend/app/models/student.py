from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float, Date, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Student(Base):
    __tablename__ = "students"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    student_code = Column(String(20), unique=True, nullable=False)
    cohort_id = Column(Integer, ForeignKey("cohorts.id"), nullable=False)
    major_id = Column(Integer, ForeignKey("majors.id"), nullable=False)
    class_admin_id = Column(Integer, ForeignKey("class_admins.id"))
    
    # Personal info
    date_of_birth = Column(Date)
    gender = Column(String(10))
    citizen_id = Column(String(20))  # CCCD
    nationality = Column(String(50), default="Việt Nam")
    ethnicity = Column(String(50))
    address = Column(Text)
    
    # Academic info
    current_semester = Column(Integer, default=1)
    total_credits_earned = Column(Integer, default=0)
    gpa_10 = Column(Float, default=0.0)
    gpa_4 = Column(Float, default=0.0)
    academic_status = Column(String(50), default="normal")  # normal, warning, probation, suspended
    enrollment_status = Column(String(50), default="active")  # active, graduated, dropped, suspended
    failed_courses = Column(Text)  # Danh sách học phần chưa đạt
    
    user = relationship("User", back_populates="student")
    cohort = relationship("Cohort", back_populates="students")
    major = relationship("Major", back_populates="students")
    class_admin = relationship("ClassAdmin", back_populates="students")
    enrollments = relationship("Enrollment", back_populates="student")
    grades = relationship("Grade", back_populates="student")
    finance_summaries = relationship("StudentFinanceSummary", back_populates="student")
    advising_sessions = relationship("AdvisingSession", back_populates="student")
    ai_plan = relationship("StudentAIPlan", back_populates="student", uselist=False)
    team_memberships = relationship("TeamMember", back_populates="student")  # Team participation
    meeting_slots = relationship("MeetingSlot", back_populates="student")  # Booked meeting slots
    advising_meetings = relationship("AdvisingMeeting", back_populates="student")  # Meeting records

class Enrollment(Base):
    __tablename__ = "enrollments"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    section_id = Column(Integer, ForeignKey("course_sections.id"), nullable=False)
    
    # Status tracking for agentic workflow
    status = Column(String(20), default="enrolled", index=True)
    # Status values:
    #   - pending: Waiting approval (from task)
    #   - waitlisted: Course full, on waitlist
    #   - approved: Approved but not yet enrolled
    #   - enrolled: Actively enrolled
    #   - dropped: Student dropped the course
    #   - withdrawn: Administratively withdrawn
    #   - completed: Course finished
    
    # Timestamps
    enrolled_at = Column(DateTime, default=datetime.utcnow)
    approved_at = Column(DateTime)  # When enrollment was approved
    dropped_at = Column(DateTime)  # When dropped
    completed_at = Column(DateTime)  # When course completed
    
    # Metadata for agentic system
    enrolled_by = Column(String(20), default="manual")  # manual, agent, system
    task_id = Column(Integer, ForeignKey("tasks.id"))  # Link to originating task
    approval_required = Column(Boolean, default=False)  # Does this need advisor approval?
    notes = Column(Text)  # Any notes about this enrollment
    
    # Relationships
    student = relationship("Student", back_populates="enrollments")
    section = relationship("CourseSection", back_populates="enrollments")
    grade = relationship("Grade", back_populates="enrollment", uselist=False)
    task = relationship("Task", foreign_keys=[task_id], backref="enrollments")

class Grade(Base):
    __tablename__ = "grades"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    enrollment_id = Column(Integer, ForeignKey("enrollments.id"), unique=True)
    
    attendance_score = Column(Float)  # Điểm chuyên cần
    midterm1_score = Column(Float)  # Kiểm tra 1
    midterm2_score = Column(Float)  # Kiểm tra 2
    midterm3_score = Column(Float)  # Kiểm tra 3 (optional)
    final_score = Column(Float)  # Điểm thi
    
    total_score_10 = Column(Float)  # Điểm TBCHP hệ 10
    total_score_4 = Column(Float)  # Điểm hệ 4
    letter_grade = Column(String(5))  # A, B+, B, C+, C, D+, D, F
    
    is_passed = Column(Boolean)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    student = relationship("Student", back_populates="grades")
    enrollment = relationship("Enrollment", back_populates="grade")

class Attendance(Base):
    __tablename__ = "attendances"
    
    id = Column(Integer, primary_key=True, index=True)
    section_id = Column(Integer, ForeignKey("course_sections.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    session_date = Column(Date, nullable=False)
    session_number = Column(Integer)  # Buổi học thứ mấy
    status = Column(String(20), default="present")  # present, absent, late, excused
    note = Column(Text)
    recorded_by = Column(Integer, ForeignKey("users.id"))
    recorded_at = Column(DateTime, default=datetime.utcnow)
    
    section = relationship("CourseSection", back_populates="attendances")
    student = relationship("Student")


class StudentAIPlan(Base):
    __tablename__ = "student_ai_plans"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, unique=True)
    plan_data = Column(JSON, nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    student = relationship("Student", back_populates="ai_plan")
