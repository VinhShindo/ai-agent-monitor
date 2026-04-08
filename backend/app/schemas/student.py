from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date, datetime

class StudentProfileBase(BaseModel):
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    citizen_id: Optional[str] = None
    nationality: Optional[str] = "Việt Nam"
    ethnicity: Optional[str] = None
    address: Optional[str] = None

class StudentProfileUpdate(StudentProfileBase):
    email: Optional[str] = None
    phone: Optional[str] = None

class StudentProfileResponse(BaseModel):
    id: int
    student_code: str
    full_name: str
    email: str
    phone: Optional[str]
    date_of_birth: Optional[date]
    gender: Optional[str]
    citizen_id: Optional[str]
    nationality: Optional[str]
    ethnicity: Optional[str]
    address: Optional[str]
    cohort_code: str
    major_name: str
    class_code: Optional[str]
    current_semester: int
    total_credits_earned: int
    gpa_10: float
    gpa_4: float
    academic_status: str
    enrollment_status: str
    advisor_name: Optional[str] = None
    advisor_email: Optional[str] = None
    advisor_phone: Optional[str] = None
    
    class Config:
        from_attributes = True

class StudentDashboardResponse(BaseModel):
    student_code: str
    full_name: str
    gpa_10: float
    gpa_4: float
    total_credits_earned: int
    total_credits_required: int
    current_term: Optional[str]
    enrolled_courses: int
    pending_tuition: float
    unread_notifications: int
    academic_status: str

class StudentRankingItem(BaseModel):
    """Item trong bảng xếp hạng"""
    id: int
    student_code: str
    full_name: str
    class_code: Optional[str]
    cohort_code: str
    major_name: str
    gpa_10: float
    gpa_4: float
    total_credits_earned: int
    current_semester: int
    rank: int  # Thứ hạng
    avatar_url: Optional[str] = None
    
    class Config:
        from_attributes = True

class StudentRankingResponse(BaseModel):
    """Response for ranking endpoint"""
    total: int
    students: List[StudentRankingItem]

class TermResponse(BaseModel):
    """Term info for dropdown"""
    id: int
    code: str
    name: str
    semester: int
    academic_year: str
    
    class Config:
        from_attributes = True

class EnrollmentCreate(BaseModel):
    section_id: int

class EnrollmentResponse(BaseModel):
    id: int
    section_id: int
    course_code: str
    course_name: str
    credits: int
    lecturer_name: Optional[str]
    room: Optional[str]
    schedule: Optional[str]
    status: str
    enrolled_at: datetime
    
    class Config:
        from_attributes = True

class TimetableItem(BaseModel):
    day_of_week: int
    start_period: int
    end_period: int
    course_code: str
    course_name: str
    room: Optional[str]
    lecturer_name: Optional[str]

class AvailableSectionItem(BaseModel):
    section_id: int
    section_code: str
    course_code: str
    course_name: str
    credits: int
    lecturer_name: Optional[str]
    room: Optional[str]
    day_of_week: Optional[int]
    start_period: Optional[int]
    end_period: Optional[int]
    schedule_text: Optional[str]
    current_students: int
    max_students: int
    prerequisites: List[str]
    prereqs_met: bool
    has_conflict: bool  # schedule conflict with already enrolled sections

class ExamScheduleItem(BaseModel):
    course_code: str
    course_name: str
    credits: int
    exam_type: str        # "midterm" | "final"
    exam_date: Optional[str]
    exam_time: Optional[str]
    exam_room: Optional[str]
    lecturer_name: Optional[str]

    class Config:
        from_attributes = True

class GradeResponse(BaseModel):
    course_code: str
    course_name: str
    credits: int
    attendance_score: Optional[float]
    midterm1_score: Optional[float]
    midterm2_score: Optional[float]
    final_score: Optional[float]
    total_score_10: Optional[float]
    total_score_4: Optional[float]
    letter_grade: Optional[str]
    is_passed: Optional[bool]
    term: str
    
    class Config:
        from_attributes = True

class AttendanceResponse(BaseModel):
    course_code: str
    course_name: str
    session_date: date
    session_number: int
    status: str
    note: Optional[str]
    
    class Config:
        from_attributes = True

class CurriculumItemResponse(BaseModel):
    semester: int
    course_code: str
    course_name: str
    credits: int
    is_required: bool
    status: str  # completed, enrolled, available, locked
    grade: Optional[str]
    prerequisites: List[str] = []  # list of prerequisite course names

class SemesterCourse(BaseModel):
    course_code: str
    course_name: str
    credits: int
    status: str
    is_required: bool


class SemesterPlan(BaseModel):
    semester: int
    courses: List[SemesterCourse]


class StudyPlanMilestone(BaseModel):
    label: str
    deadline: Optional[str] = None
    milestone_type: Optional[str] = None


class StudyPlanNode(BaseModel):
    id: str
    title: str
    semester: str
    description: str
    status: str
    credits: Optional[int] = None
    skills: List[str] = Field(default_factory=list)
    milestones: List[StudyPlanMilestone] = Field(default_factory=list)
    career_roles: List[str] = Field(default_factory=list)


class StudyPlanDependency(BaseModel):
    source: str
    target: str
    label: Optional[str] = None


class StudyPlanRecommendation(BaseModel):
    focus_area: str
    summary: str
    actions: List[str] = Field(default_factory=list)
    priority: str = "medium"


class CareerPath(BaseModel):
    role: str
    readiness: str
    description: str
    unlocked_after: List[str] = Field(default_factory=list)
    key_skills: List[str] = Field(default_factory=list)
    suggested_actions: List[str] = Field(default_factory=list)
    hiring_trend: Optional[str] = None


class AIStudyPlan(BaseModel):
    overview: str
    timeline: List[StudyPlanNode] = Field(default_factory=list)
    dependencies: List[StudyPlanDependency] = Field(default_factory=list)
    recommendations: List[StudyPlanRecommendation] = Field(default_factory=list)
    career_paths: List[CareerPath] = Field(default_factory=list)


class StudyPlanResponse(BaseModel):
    total_credits_required: int
    total_credits_earned: int
    progress_percent: float
    semesters: List[SemesterPlan] = Field(default_factory=list)
    ai_plan: Optional[AIStudyPlan] = None
    ai_plan_generated_at: Optional[datetime] = None
