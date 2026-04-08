from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date

# Cohort
class CohortBase(BaseModel):
    code: str
    name: str
    start_year: int
    total_credits: int

class CohortCreate(CohortBase):
    pass

class CohortUpdate(BaseModel):
    name: Optional[str] = None
    total_credits: Optional[int] = None
    is_active: Optional[bool] = None

class CohortResponse(CohortBase):
    id: int
    is_active: bool
    end_year: Optional[int] = None
    student_count: Optional[int] = None
    status: Optional[str] = None
    
    class Config:
        from_attributes = True

# Major
class MajorBase(BaseModel):
    code: str
    name: str
    description: Optional[str] = None

class MajorCreate(MajorBase):
    pass

class MajorUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class MajorResponse(MajorBase):
    id: int
    is_active: bool
    total_credits: Optional[int] = None
    department: Optional[str] = None
    student_count: Optional[int] = None
    status: Optional[str] = None
    
    class Config:
        from_attributes = True

# CohortMajor
class CohortMajorBase(BaseModel):
    cohort_id: int
    major_id: int
    total_credits: Optional[int] = None

class CohortMajorCreate(CohortMajorBase):
    pass

class CohortMajorResponse(CohortMajorBase):
    id: int
    cohort: Optional[CohortResponse] = None
    major: Optional[MajorResponse] = None
    
    class Config:
        from_attributes = True

# Course
class CourseBase(BaseModel):
    code: str
    name: str
    credits: int
    theory_periods: Optional[int] = 0
    practice_periods: Optional[int] = 0
    description: Optional[str] = None

class CourseCreate(CourseBase):
    pass

class CourseUpdate(BaseModel):
    name: Optional[str] = None
    credits: Optional[int] = None
    theory_periods: Optional[int] = None
    practice_periods: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class CourseResponse(CourseBase):
    id: int
    is_active: bool
    course_type: Optional[str] = None
    department: Optional[str] = None
    student_count: Optional[int] = None
    status: Optional[str] = None
    
    class Config:
        from_attributes = True

# CoursePrerequisite
class CoursePrerequisiteBase(BaseModel):
    course_id: int
    prerequisite_id: int

class CoursePrerequisiteCreate(CoursePrerequisiteBase):
    pass

class CoursePrerequisiteResponse(CoursePrerequisiteBase):
    id: int
    
    class Config:
        from_attributes = True

# Term
class TermBase(BaseModel):
    code: str
    name: str
    academic_year: str
    semester: int
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    registration_start: Optional[datetime] = None
    registration_end: Optional[datetime] = None

class TermCreate(TermBase):
    pass

class TermUpdate(BaseModel):
    name: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    registration_start: Optional[datetime] = None
    registration_end: Optional[datetime] = None
    is_current: Optional[bool] = None

class TermResponse(TermBase):
    id: int
    is_current: bool
    status: Optional[str] = None
    
    class Config:
        from_attributes = True

# Curriculum
class CurriculumBase(BaseModel):
    cohort_major_id: int
    course_id: int
    semester: int
    is_required: bool = True

class CurriculumCreate(CurriculumBase):
    pass

class CurriculumUpdate(BaseModel):
    semester: Optional[int] = None
    is_required: Optional[bool] = None

class CurriculumResponse(CurriculumBase):
    id: int
    course: Optional[CourseResponse] = None
    
    class Config:
        from_attributes = True

# ClassAdmin
class ClassAdminBase(BaseModel):
    code: str
    name: str
    cohort_id: int
    major_id: int
    advisor_id: Optional[int] = None

class ClassAdminCreate(ClassAdminBase):
    pass

class ClassAdminUpdate(BaseModel):
    name: Optional[str] = None
    advisor_id: Optional[int] = None

class ClassAdminResponse(ClassAdminBase):
    id: int
    cohort_name: Optional[str] = None
    major_name: Optional[str] = None
    advisor_name: Optional[str] = None
    student_count: Optional[int] = None
    status: Optional[str] = None
    
    class Config:
        from_attributes = True

# CourseSection
class CourseSectionBase(BaseModel):
    code: str
    course_id: int
    term_id: int
    lecturer_id: Optional[int] = None
    max_students: int = 50
    room: Optional[str] = None
    day_of_week: Optional[int] = None
    start_period: Optional[int] = None
    end_period: Optional[int] = None
    shift: Optional[str] = None

class CourseSectionCreate(CourseSectionBase):
    pass

class CourseSectionUpdate(BaseModel):
    lecturer_id: Optional[int] = None
    max_students: Optional[int] = None
    room: Optional[str] = None
    day_of_week: Optional[int] = None
    start_period: Optional[int] = None
    end_period: Optional[int] = None
    shift: Optional[str] = None
    status: Optional[str] = None

class CourseSectionResponse(CourseSectionBase):
    id: int
    current_students: int
    status: str
    course: Optional[CourseResponse] = None
    lecturer_name: Optional[str] = None
    schedule: Optional[str] = None
    
    class Config:
        from_attributes = True
