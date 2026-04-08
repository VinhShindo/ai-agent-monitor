from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date

class LecturerProfileResponse(BaseModel):
    id: int
    lecturer_code: str
    full_name: str
    email: str
    phone: Optional[str]
    department: Optional[str]
    title: Optional[str]
    specialization: Optional[str]
    is_advisor: bool

class LecturerProfileUpdate(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    title: Optional[str] = None
    specialization: Optional[str] = None

class LecturerDashboardResponse(BaseModel):
    full_name: str
    department: Optional[str]
    title: Optional[str]
    total_sections: int
    total_students: int
    pending_attendance: int
    pending_grades: int

class SectionStudentResponse(BaseModel):
    student_id: int
    student_code: str
    full_name: str
    email: str
    class_code: Optional[str]

class AttendanceCreate(BaseModel):
    section_id: int
    session_date: date
    session_number: int
    attendances: List[dict]  # [{student_id, status, note}]

class AttendanceRecord(BaseModel):
    student_id: int
    student_code: str
    full_name: str
    status: str
    note: Optional[str]

class GradeUpdate(BaseModel):
    enrollment_id: int
    attendance_score: Optional[float] = None
    midterm1_score: Optional[float] = None
    midterm2_score: Optional[float] = None
    midterm3_score: Optional[float] = None
    final_score: Optional[float] = None

class GradeListUpdate(BaseModel):
    grades: List[GradeUpdate]

class SectionGradeResponse(BaseModel):
    enrollment_id: int
    student_code: str
    full_name: str
    attendance_score: Optional[float]
    midterm1_score: Optional[float]
    midterm2_score: Optional[float]
    final_score: Optional[float]
    total_score_10: Optional[float]
    letter_grade: Optional[str]

class NotificationCreate(BaseModel):
    recipient_ids: List[int]
    title: str
    content: str
    notification_type: str = "announcement"
