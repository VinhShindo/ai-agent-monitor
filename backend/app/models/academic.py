from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Date, Time, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Cohort(Base):
    __tablename__ = "cohorts"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, nullable=False)  # K16, K17, K18, K19
    name = Column(String(100), nullable=False)
    start_year = Column(Integer, nullable=False)
    total_credits = Column(Integer, nullable=False)  # 141, 165, 166...
    is_active = Column(Boolean, default=True)
    
    cohort_majors = relationship("CohortMajor", back_populates="cohort")
    students = relationship("Student", back_populates="cohort")

class Major(Base):
    __tablename__ = "majors"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    
    cohort_majors = relationship("CohortMajor", back_populates="major")
    students = relationship("Student", back_populates="major")

class CohortMajor(Base):
    __tablename__ = "cohort_majors"
    
    id = Column(Integer, primary_key=True, index=True)
    cohort_id = Column(Integer, ForeignKey("cohorts.id"), nullable=False)
    major_id = Column(Integer, ForeignKey("majors.id"), nullable=False)
    total_credits = Column(Integer)
    
    cohort = relationship("Cohort", back_populates="cohort_majors")
    major = relationship("Major", back_populates="cohort_majors")
    curriculum_items = relationship("Curriculum", back_populates="cohort_major")

class Course(Base):
    __tablename__ = "courses"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    credits = Column(Integer, nullable=False)
    theory_periods = Column(Integer, default=0)
    practice_periods = Column(Integer, default=0)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    
    prerequisites = relationship("CoursePrerequisite", foreign_keys="CoursePrerequisite.course_id", back_populates="course")
    prerequisite_for = relationship("CoursePrerequisite", foreign_keys="CoursePrerequisite.prerequisite_id", back_populates="prerequisite")
    curriculum_items = relationship("Curriculum", back_populates="course")
    sections = relationship("CourseSection", back_populates="course")

class CoursePrerequisite(Base):
    __tablename__ = "course_prerequisites"
    
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    prerequisite_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    
    course = relationship("Course", foreign_keys=[course_id], back_populates="prerequisites")
    prerequisite = relationship("Course", foreign_keys=[prerequisite_id], back_populates="prerequisite_for")

class Term(Base):
    __tablename__ = "terms"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)  # 2024-1, 2024-2, 2024-3
    name = Column(String(100), nullable=False)
    academic_year = Column(String(20), nullable=False)
    semester = Column(Integer, nullable=False)  # 1, 2, 3
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    registration_start = Column(DateTime)
    registration_end = Column(DateTime)
    is_current = Column(Boolean, default=False)
    
    sections = relationship("CourseSection", back_populates="term")
    finance_summaries = relationship("StudentFinanceSummary", back_populates="term")

class Curriculum(Base):
    __tablename__ = "curriculum"
    
    id = Column(Integer, primary_key=True, index=True)
    cohort_major_id = Column(Integer, ForeignKey("cohort_majors.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    semester = Column(Integer, nullable=False)  # Kỳ theo CTĐT (1-8)
    is_required = Column(Boolean, default=True)
    
    cohort_major = relationship("CohortMajor", back_populates="curriculum_items")
    course = relationship("Course", back_populates="curriculum_items")

class ClassAdmin(Base):
    __tablename__ = "class_admins"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)  # D16CNTT1
    name = Column(String(100), nullable=False)
    cohort_id = Column(Integer, ForeignKey("cohorts.id"), nullable=False)
    major_id = Column(Integer, ForeignKey("majors.id"), nullable=False)
    advisor_id = Column(Integer, ForeignKey("lecturers.id"))
    
    cohort = relationship("Cohort")
    major = relationship("Major")
    advisor = relationship("Lecturer", back_populates="advised_classes")
    students = relationship("Student", back_populates="class_admin")

class CourseSection(Base):
    __tablename__ = "course_sections"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), nullable=False)  # INT1234-01
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    term_id = Column(Integer, ForeignKey("terms.id"), nullable=False)
    lecturer_id = Column(Integer, ForeignKey("lecturers.id"))
    max_students = Column(Integer, default=50)
    current_students = Column(Integer, default=0)
    room = Column(String(50))
    day_of_week = Column(Integer)  # 0=Monday, 6=Sunday
    start_period = Column(Integer)  # Tiết bắt đầu
    end_period = Column(Integer)  # Tiết kết thúc
    shift = Column(String(10))  # morning/afternoon
    status = Column(String(20), default="open")  # open, closed, cancelled
    midterm_exam_date = Column(Date, nullable=True)
    midterm_exam_time = Column(String(20), nullable=True)  # e.g. "07:30-09:30"
    midterm_exam_room = Column(String(50), nullable=True)
    final_exam_date = Column(Date, nullable=True)
    final_exam_time = Column(String(20), nullable=True)
    final_exam_room = Column(String(50), nullable=True)
    
    course = relationship("Course", back_populates="sections")
    term = relationship("Term", back_populates="sections")
    lecturer = relationship("Lecturer", back_populates="sections")
    enrollments = relationship("Enrollment", back_populates="section")
    attendances = relationship("Attendance", back_populates="section")
    teams = relationship("Team", back_populates="section")  # Project teams in this section
