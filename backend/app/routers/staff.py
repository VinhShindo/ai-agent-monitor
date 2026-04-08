from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, Integer
from typing import List, Optional
from datetime import datetime, timedelta
from pathlib import Path
from app.database import get_db
from app.models.user import User
from app.models.academic import (
    Cohort, Major, CohortMajor, Course, CoursePrerequisite,
    Curriculum, Term, ClassAdmin, CourseSection
)
from app.models.student import Student, Enrollment
from app.models.lecturer import Lecturer
from app.models.finance import StudentFinanceSummary, FinanceTransaction
from app.models.document import Document, DocumentTag
from app.models.advising import Notification
from app.schemas.academic import *
from app.schemas.finance import StaffFinanceSummary, TransactionResponse
from app.schemas.document import DocumentCreate, DocumentResponse
from app.schemas.advising import AIQueryRequest, AIQueryResponse, RiskAnalysisRequest, RiskAnalysisResponse
from app.services.auth import get_staff_user
from app.services.gemini_ai import gemini_service

router = APIRouter(prefix="/staff", tags=["Staff"])

# ============ DASHBOARD ============
@router.get("/dashboard")
async def get_dashboard(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    """Tổng quan hệ thống cho giáo vụ"""
    total_students = db.query(Student).count()
    total_lecturers = db.query(Lecturer).count()
    total_sections = db.query(CourseSection).count()
    total_courses = db.query(Course).count()
    current_term = db.query(Term).filter(Term.is_current == True).first()
    return {
        "total_students": total_students,
        "total_lecturers": total_lecturers,
        "total_sections": total_sections,
        "total_courses": total_courses,
        "current_term": {
            "id": current_term.id,
            "code": current_term.code,
            "name": current_term.name,
            "start_date": current_term.start_date.isoformat() if current_term.start_date else None,
            "end_date": current_term.end_date.isoformat() if current_term.end_date else None,
            "registration_start": None,
            "registration_end": None,
        } if current_term else None,
    }

# ============ COHORTS ============
@router.get("/cohorts", response_model=List[CohortResponse])
async def list_cohorts(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cohorts = db.query(Cohort).all()
    student_counts = {
        cohort_id: int(cnt)
        for cohort_id, cnt in (
            db.query(Student.cohort_id, func.count(Student.id))
            .group_by(Student.cohort_id)
            .all()
        )
    }
    return [
        {
            "id": c.id,
            "code": c.code,
            "name": c.name,
            "start_year": c.start_year,
            "total_credits": c.total_credits,
            "is_active": c.is_active,
            "end_year": c.start_year + 4,
            "student_count": student_counts.get(c.id, 0),
            "status": "Đang hoạt động" if c.is_active else "Ngừng hoạt động",
        }
        for c in cohorts
    ]

@router.post("/cohorts", response_model=CohortResponse)
async def create_cohort(data: CohortCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cohort = Cohort(**data.model_dump())
    db.add(cohort)
    db.commit()
    db.refresh(cohort)
    return cohort

@router.get("/cohorts/{id}", response_model=CohortResponse)
async def get_cohort(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cohort = db.query(Cohort).filter(Cohort.id == id).first()
    if not cohort:
        raise HTTPException(404, "Not found")
    return cohort

@router.put("/cohorts/{id}", response_model=CohortResponse)
async def update_cohort(id: int, data: CohortUpdate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cohort = db.query(Cohort).filter(Cohort.id == id).first()
    if not cohort:
        raise HTTPException(404, "Not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(cohort, k, v)
    db.commit()
    db.refresh(cohort)
    return cohort

@router.delete("/cohorts/{id}")
async def delete_cohort(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cohort = db.query(Cohort).filter(Cohort.id == id).first()
    if not cohort:
        raise HTTPException(404, "Not found")
    db.delete(cohort)
    db.commit()
    return {"message": "Deleted"}

# ============ MAJORS ============
@router.get("/majors", response_model=List[MajorResponse])
async def list_majors(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    majors = db.query(Major).all()
    student_counts = {
        major_id: int(cnt)
        for major_id, cnt in (
            db.query(Student.major_id, func.count(Student.id))
            .group_by(Student.major_id)
            .all()
        )
    }
    major_credits = {
        major_id: int(max_credits)
        for major_id, max_credits in (
            db.query(CohortMajor.major_id, func.max(CohortMajor.total_credits))
            .group_by(CohortMajor.major_id)
            .all()
        )
        if max_credits is not None
    }
    return [
        {
            "id": m.id,
            "code": m.code,
            "name": m.name,
            "description": m.description,
            "is_active": m.is_active,
            "total_credits": major_credits.get(m.id),
            "department": m.description or "Khoa Công nghệ thông tin",
            "student_count": student_counts.get(m.id, 0),
            "status": "Đang mở" if m.is_active else "Đã khóa",
        }
        for m in majors
    ]

@router.post("/majors", response_model=MajorResponse)
async def create_major(data: MajorCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    major = Major(**data.model_dump())
    db.add(major)
    db.commit()
    db.refresh(major)
    return major

@router.get("/majors/{id}", response_model=MajorResponse)
async def get_major(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    major = db.query(Major).filter(Major.id == id).first()
    if not major:
        raise HTTPException(404, "Not found")
    return major

@router.put("/majors/{id}", response_model=MajorResponse)
async def update_major(id: int, data: MajorUpdate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    major = db.query(Major).filter(Major.id == id).first()
    if not major:
        raise HTTPException(404, "Not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(major, k, v)
    db.commit()
    db.refresh(major)
    return major

@router.delete("/majors/{id}")
async def delete_major(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    major = db.query(Major).filter(Major.id == id).first()
    if not major:
        raise HTTPException(404, "Not found")
    db.delete(major)
    db.commit()
    return {"message": "Deleted"}

# ============ COHORT-MAJORS ============
@router.get("/cohort-majors", response_model=List[CohortMajorResponse])
async def list_cohort_majors(cohort_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    q = db.query(CohortMajor)
    if cohort_id:
        q = q.filter(CohortMajor.cohort_id == cohort_id)
    return q.all()

@router.post("/cohort-majors", response_model=CohortMajorResponse)
async def create_cohort_major(data: CohortMajorCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cm = CohortMajor(**data.model_dump())
    db.add(cm)
    db.commit()
    db.refresh(cm)
    return cm

@router.delete("/cohort-majors/{id}")
async def delete_cohort_major(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cm = db.query(CohortMajor).filter(CohortMajor.id == id).first()
    if not cm:
        raise HTTPException(404, "Not found")
    db.delete(cm)
    db.commit()
    return {"message": "Deleted"}

# ============ COURSES ============
@router.get("/courses", response_model=List[CourseResponse])
async def list_courses(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    courses = db.query(Course).all()

    required_map = {
        course_id: bool(required_count > 0)
        for course_id, required_count in (
            db.query(Curriculum.course_id, func.sum(func.cast(Curriculum.is_required, Integer)))
            .group_by(Curriculum.course_id)
            .all()
        )
    }

    enrollment_counts = {
        course_id: int(cnt or 0)
        for course_id, cnt in (
            db.query(CourseSection.course_id, func.count(func.distinct(Enrollment.student_id)))
            .join(Enrollment, Enrollment.section_id == CourseSection.id, isouter=True)
            .group_by(CourseSection.course_id)
            .all()
        )
    }

    section_current_counts = {
        course_id: int(total or 0)
        for course_id, total in (
            db.query(CourseSection.course_id, func.sum(CourseSection.current_students))
            .group_by(CourseSection.course_id)
            .all()
        )
    }

    return [
        {
            "id": c.id,
            "code": c.code,
            "name": c.name,
            "credits": c.credits,
            "theory_periods": c.theory_periods or 0,
            "practice_periods": c.practice_periods or 0,
            "description": c.description,
            "is_active": c.is_active,
            "course_type": "required" if required_map.get(c.id, False) else "elective",
            "department": "Khoa Công nghệ thông tin",
            "student_count": (
                enrollment_counts.get(c.id, 0)
                if enrollment_counts.get(c.id, 0) > 0
                else section_current_counts.get(c.id, 0)
            ),
            "status": "Đang mở" if c.is_active else "Đã khóa",
        }
        for c in courses
    ]

@router.post("/courses", response_model=CourseResponse)
async def create_course(data: CourseCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    course = Course(**data.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course

@router.get("/courses/{id}", response_model=CourseResponse)
async def get_course(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    course = db.query(Course).filter(Course.id == id).first()
    if not course:
        raise HTTPException(404, "Not found")
    return course

@router.put("/courses/{id}", response_model=CourseResponse)
async def update_course(id: int, data: CourseUpdate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    course = db.query(Course).filter(Course.id == id).first()
    if not course:
        raise HTTPException(404, "Not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(course, k, v)
    db.commit()
    db.refresh(course)
    return course

@router.delete("/courses/{id}")
async def delete_course(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    course = db.query(Course).filter(Course.id == id).first()
    if not course:
        raise HTTPException(404, "Not found")
    db.delete(course)
    db.commit()
    return {"message": "Deleted"}

# ============ COURSE PREREQUISITES ============
@router.get("/course-prerequisites", response_model=List[CoursePrerequisiteResponse])
async def list_prerequisites(course_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    q = db.query(CoursePrerequisite)
    if course_id:
        q = q.filter(CoursePrerequisite.course_id == course_id)
    return q.all()

@router.post("/course-prerequisites", response_model=CoursePrerequisiteResponse)
async def create_prerequisite(data: CoursePrerequisiteCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    prereq = CoursePrerequisite(**data.model_dump())
    db.add(prereq)
    db.commit()
    db.refresh(prereq)
    return prereq

@router.delete("/course-prerequisites/{id}")
async def delete_prerequisite(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    prereq = db.query(CoursePrerequisite).filter(CoursePrerequisite.id == id).first()
    if not prereq:
        raise HTTPException(404, "Not found")
    db.delete(prereq)
    db.commit()
    return {"message": "Deleted"}

# ============ CURRICULUM ============
@router.get("/curriculum", response_model=List[CurriculumResponse])
async def list_curriculum(cohort_major_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    q = db.query(Curriculum)
    if cohort_major_id:
        q = q.filter(Curriculum.cohort_major_id == cohort_major_id)
    return q.order_by(Curriculum.semester).all()

@router.post("/curriculum", response_model=CurriculumResponse)
async def create_curriculum(data: CurriculumCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    curr = Curriculum(**data.model_dump())
    db.add(curr)
    db.commit()
    db.refresh(curr)
    return curr

@router.put("/curriculum/{id}", response_model=CurriculumResponse)
async def update_curriculum(id: int, data: CurriculumUpdate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    curr = db.query(Curriculum).filter(Curriculum.id == id).first()
    if not curr:
        raise HTTPException(404, "Not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(curr, k, v)
    db.commit()
    db.refresh(curr)
    return curr

@router.delete("/curriculum/{id}")
async def delete_curriculum(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    curr = db.query(Curriculum).filter(Curriculum.id == id).first()
    if not curr:
        raise HTTPException(404, "Not found")
    db.delete(curr)
    db.commit()
    return {"message": "Deleted"}

# ============ TERMS ============
@router.get("/terms", response_model=List[TermResponse])
async def list_terms(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    terms = db.query(Term).order_by(Term.academic_year.desc(), Term.semester.desc()).all()

    def _registration_window(t: Term):
        if t.registration_start and t.registration_end:
            return t.registration_start, t.registration_end

        if t.start_date:
            return t.start_date - timedelta(days=30), t.start_date - timedelta(days=1)

        if t.end_date:
            start_est = t.end_date - timedelta(days=120)
            return start_est - timedelta(days=30), start_est - timedelta(days=1)

        return None, None

    return [
        {
            "id": t.id,
            "code": t.code,
            "name": t.name,
            "academic_year": t.academic_year,
            "semester": t.semester,
            "start_date": t.start_date,
            "end_date": t.end_date,
            "registration_start": _registration_window(t)[0],
            "registration_end": _registration_window(t)[1],
            "is_current": t.is_current,
            "status": "Đang mở" if t.is_current else "Đóng",
        }
        for t in terms
    ]

@router.post("/terms", response_model=TermResponse)
async def create_term(data: TermCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    term = Term(**data.model_dump())
    db.add(term)
    db.commit()
    db.refresh(term)
    return term

@router.put("/terms/{id}", response_model=TermResponse)
async def update_term(id: int, data: TermUpdate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    term = db.query(Term).filter(Term.id == id).first()
    if not term:
        raise HTTPException(404, "Not found")
    if data.is_current:
        db.query(Term).update({Term.is_current: False})
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(term, k, v)
    db.commit()
    db.refresh(term)
    return term

@router.delete("/terms/{id}")
async def delete_term(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    term = db.query(Term).filter(Term.id == id).first()
    if not term:
        raise HTTPException(404, "Not found")
    db.delete(term)
    db.commit()
    return {"message": "Deleted"}

# ============ CLASSES ============
@router.get("/classes", response_model=List[ClassAdminResponse])
async def list_classes(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    classes = db.query(ClassAdmin).options(
        joinedload(ClassAdmin.cohort),
        joinedload(ClassAdmin.major),
        joinedload(ClassAdmin.advisor).joinedload(Lecturer.user)
    ).all()
    student_counts = {
        class_id: int(cnt)
        for class_id, cnt in (
            db.query(Student.class_admin_id, func.count(Student.id))
            .group_by(Student.class_admin_id)
            .all()
        )
    }
    return [
        {
            "id": c.id,
            "code": c.code,
            "name": c.name,
            "cohort_id": c.cohort_id,
            "major_id": c.major_id,
            "advisor_id": c.advisor_id,
            "cohort_name": c.cohort.name if c.cohort else None,
            "major_name": c.major.name if c.major else None,
            "advisor_name": c.advisor.user.full_name if c.advisor and c.advisor.user else None,
            "student_count": student_counts.get(c.id, 0),
            "status": "Đang hoạt động",
        }
        for c in classes
    ]

@router.post("/classes", response_model=ClassAdminResponse)
async def create_class(data: ClassAdminCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cls = ClassAdmin(**data.model_dump())
    db.add(cls)
    db.commit()
    db.refresh(cls)
    return cls

@router.put("/classes/{id}", response_model=ClassAdminResponse)
async def update_class(id: int, data: ClassAdminUpdate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cls = db.query(ClassAdmin).filter(ClassAdmin.id == id).first()
    if not cls:
        raise HTTPException(404, "Not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(cls, k, v)
    db.commit()
    db.refresh(cls)
    return cls

@router.delete("/classes/{id}")
async def delete_class(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    cls = db.query(ClassAdmin).filter(ClassAdmin.id == id).first()
    if not cls:
        raise HTTPException(404, "Not found")
    db.delete(cls)
    db.commit()
    return {"message": "Deleted"}

# ============ LECTURERS LIST (for staff assignment) ============
@router.get("/lecturers")
async def list_lecturers(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    lecturers = db.query(Lecturer).options(joinedload(Lecturer.user)).all()
    return [
        {
            "id": lec.id,
            "full_name": lec.user.full_name if lec.user else "",
            "email": lec.user.email if lec.user else "",
            "employee_code": lec.lecturer_code or "",
            "department": lec.department or "",
        }
        for lec in lecturers
    ]

# ============ COURSE SECTIONS ============
@router.get("/course-sections", response_model=List[CourseSectionResponse])
async def list_sections(term_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    q = db.query(CourseSection).options(
        joinedload(CourseSection.course),
        joinedload(CourseSection.lecturer).joinedload(Lecturer.user)
    )
    if term_id:
        q = q.filter(CourseSection.term_id == term_id)
    sections = q.all()

    day_names = {
        0: "Thứ 2",
        1: "Thứ 3",
        2: "Thứ 4",
        3: "Thứ 5",
        4: "Thứ 6",
        5: "Thứ 7",
        6: "Chủ nhật",
    }

    def _schedule(sec: CourseSection) -> Optional[str]:
        if sec.day_of_week is None or sec.start_period is None or sec.end_period is None:
            return None
        day = day_names.get(sec.day_of_week, f"Thứ {sec.day_of_week}")
        shift = f" ({sec.shift})" if sec.shift else ""
        return f"{day} tiết {sec.start_period}-{sec.end_period}{shift}"

    return [
        {
            "id": s.id,
            "code": s.code,
            "course_id": s.course_id,
            "term_id": s.term_id,
            "lecturer_id": s.lecturer_id,
            "max_students": s.max_students,
            "current_students": s.current_students,
            "room": s.room,
            "day_of_week": s.day_of_week,
            "start_period": s.start_period,
            "end_period": s.end_period,
            "shift": s.shift,
            "status": s.status,
            "course": s.course,
            "lecturer_name": s.lecturer.user.full_name if s.lecturer and s.lecturer.user else None,
            "schedule": _schedule(s),
        }
        for s in sections
    ]

@router.post("/course-sections", response_model=CourseSectionResponse)
async def create_section(data: CourseSectionCreate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    section = CourseSection(**data.model_dump())
    db.add(section)
    db.commit()
    db.refresh(section)
    return section

@router.put("/course-sections/{id}", response_model=CourseSectionResponse)
async def update_section(id: int, data: CourseSectionUpdate, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    section = db.query(CourseSection).filter(CourseSection.id == id).first()
    if not section:
        raise HTTPException(404, "Not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(section, k, v)
    db.commit()
    db.refresh(section)
    return section

@router.put("/course-sections/{id}/lecturer")
async def assign_lecturer(id: int, lecturer_id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    section = db.query(CourseSection).filter(CourseSection.id == id).first()
    if not section:
        raise HTTPException(404, "Section not found")
    lecturer = db.query(Lecturer).filter(Lecturer.id == lecturer_id).first()
    if not lecturer:
        raise HTTPException(404, "Lecturer not found")
    section.lecturer_id = lecturer_id
    db.commit()
    return {"message": "Lecturer assigned"}

@router.delete("/course-sections/{id}")
async def delete_section(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    section = db.query(CourseSection).filter(CourseSection.id == id).first()
    if not section:
        raise HTTPException(404, "Not found")
    db.delete(section)
    db.commit()
    return {"message": "Deleted"}

# ============ FINANCE ============
@router.get("/finance/summary")
async def get_finance_summary(term_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    if not term_id:
        term = db.query(Term).filter(Term.is_current == True).first()
        term_id = term.id if term else None

    q = db.query(
        func.sum(StudentFinanceSummary.tuition_fee),
        func.sum(StudentFinanceSummary.paid_amount),
        func.sum(StudentFinanceSummary.debt_amount),
    )
    if term_id:
        q = q.filter(StudentFinanceSummary.term_id == term_id)

    total_expected, total_paid, total_debt = q.first() or (0, 0, 0)
    total_expected = float(total_expected or 0)
    total_paid = float(total_paid or 0)
    total_debt = float(total_debt or 0)
    payment_rate = (total_paid / total_expected * 100) if total_expected > 0 else 0.0

    return {
        "total_expected": total_expected,
        "total_paid": total_paid,
        "total_debt": total_debt,
        "payment_rate": round(payment_rate, 2),
    }

@router.get("/finance/transactions")
async def get_transactions(term_id: Optional[int] = None, status: Optional[str] = None, limit: int = 100, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    q = db.query(FinanceTransaction, StudentFinanceSummary, Student, User).join(
        StudentFinanceSummary, FinanceTransaction.summary_id == StudentFinanceSummary.id
    ).join(
        Student, StudentFinanceSummary.student_id == Student.id
    ).join(
        User, Student.user_id == User.id
    )
    if term_id:
        q = q.filter(StudentFinanceSummary.term_id == term_id)
    if status:
        q = q.filter(StudentFinanceSummary.status == status)
    rows = q.order_by(FinanceTransaction.transaction_date.desc()).limit(limit).all()
    result = []
    for tx, sfs, stu, stu_user in rows:
        result.append({
            "id": tx.id,
            "student_id": stu.id,
            "student_code": stu.student_code,
            "student_name": stu_user.full_name if stu_user else "",
            "amount": tx.amount,
            "transaction_type": tx.transaction_type,
            "description": tx.note or "",
            "status": sfs.status,
            "created_at": tx.transaction_date.isoformat() if tx.transaction_date else "",
        })
    return result

# ============ DOCUMENTS ============
@router.post("/documents/upload", response_model=DocumentResponse)
async def upload_staff_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(None),
    description: str = Form(None),
    category: str = Form("general"),
    is_public: str = Form("true"),
    tags: str = Form(None),
    user: User = Depends(get_staff_user),
    db: Session = Depends(get_db)
):
    """Upload tài liệu giáo vụ kèm file"""
    import json, os
    from app.services.document_processor import document_processor
    file_extension = os.path.splitext(file.filename)[1].lower()
    if not document_processor.is_supported(file.filename):
        supported = ', '.join(document_processor.get_supported_extensions())
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_extension}. Supported: {supported}")

    upload_dir = Path("uploads/documents")
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"{user.id}_{int(datetime.now().timestamp())}_{file.filename}"
    file_path = upload_dir / file_name
    try:
        with open(file_path, "wb") as buf:
            content = await file.read()
            buf.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Lỗi lưu file")

    tag_list = []
    if tags:
        try:
            tag_list = json.loads(tags)
        except:
            tag_list = [t.strip() for t in tags.split(',') if t.strip()]

    is_public_bool = is_public.lower() in ('true', '1', 'yes') if isinstance(is_public, str) else bool(is_public)

    doc = Document(
        title=title or file.filename,
        description=description,
        category=category,
        is_public=is_public_bool,
        file_path=str(file_path),
        file_type=file.content_type,
        file_size=len(content),
        uploaded_by=user.id,
        vector_indexed=False,
        index_status='pending'
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    if tag_list:
        for tag in tag_list:
            db.add(DocumentTag(document_id=doc.id, tag=tag))
        db.commit()
    return DocumentResponse(
        id=doc.id, title=doc.title, description=doc.description, category=doc.category,
        course_id=doc.course_id, major_id=doc.major_id, is_public=doc.is_public,
        file_path=doc.file_path, file_type=doc.file_type, file_size=doc.file_size,
        uploaded_by=doc.uploaded_by, created_at=doc.created_at, tags=tag_list
    )

@router.get("/documents", response_model=List[DocumentResponse])
async def list_documents(category: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    q = db.query(Document)
    if category:
        q = q.filter(Document.category == category)
    docs = q.order_by(Document.created_at.desc()).all()
    return [DocumentResponse(
        id=d.id, title=d.title, description=d.description, category=d.category,
        course_id=d.course_id, major_id=d.major_id, is_public=d.is_public,
        file_path=d.file_path, file_type=d.file_type, file_size=d.file_size,
        uploaded_by=d.uploaded_by, created_at=d.created_at,
        tags=[t.tag for t in d.tags] if d.tags else []
    ) for d in docs]

@router.post("/documents", response_model=DocumentResponse)
async def create_document(data: DocumentCreate, db: Session = Depends(get_db), user: User = Depends(get_staff_user)):
    doc = Document(
        title=data.title, description=data.description, category=data.category,
        course_id=data.course_id, major_id=data.major_id, is_public=data.is_public,
        uploaded_by=user.id
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    if data.tags:
        for tag in data.tags:
            db.add(DocumentTag(document_id=doc.id, tag=tag))
        db.commit()
    return DocumentResponse(
        id=doc.id, title=doc.title, description=doc.description, category=doc.category,
        course_id=doc.course_id, major_id=doc.major_id, is_public=doc.is_public,
        file_path=doc.file_path, file_type=doc.file_type, file_size=doc.file_size,
        uploaded_by=doc.uploaded_by, created_at=doc.created_at, tags=data.tags or []
    )

@router.delete("/documents/{id}")
async def delete_document(id: int, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    doc = db.query(Document).filter(Document.id == id).first()
    if not doc:
        raise HTTPException(404, "Not found")
    db.delete(doc)
    db.commit()
    return {"message": "Deleted"}

# ============ NOTIFICATIONS ============
@router.get("/notifications")
async def list_notifications(limit: int = 50, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    return db.query(Notification).order_by(Notification.created_at.desc()).limit(limit).all()

@router.post("/notifications")
async def create_notification(title: str, content: str, recipient_ids: List[int], db: Session = Depends(get_db), user: User = Depends(get_staff_user)):
    for rid in recipient_ids:
        db.add(Notification(sender_id=user.id, recipient_id=rid, title=title, content=content, notification_type="announcement"))
    db.commit()
    return {"message": f"Sent to {len(recipient_ids)} users"}

# ============ REPORTS & ANALYTICS ============
@router.get("/reports/{report_type}")
async def get_report(report_type: str, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    if report_type == "students":
        count = db.query(Student).count()
        return {"type": "students", "total": count}
    elif report_type == "courses":
        count = db.query(Course).count()
        return {"type": "courses", "total": count}
    elif report_type == "sections":
        count = db.query(CourseSection).count()
        return {"type": "sections", "total": count}
    else:
        raise HTTPException(400, "Unknown report type")

@router.get("/analytics")
async def get_analytics(db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    return {
        "total_students": db.query(Student).count(),
        "total_lecturers": db.query(Lecturer).count(),
        "total_courses": db.query(Course).count(),
        "total_sections": db.query(CourseSection).count(),
        "active_terms": db.query(Term).filter(Term.is_current == True).count()
    }

@router.post("/ai-analytics/query", response_model=AIQueryResponse)
async def ai_analytics_query(request: AIQueryRequest, db: Session = Depends(get_db), _: User = Depends(get_staff_user)):
    # Automatically gather real context from the DB
    auto_context: dict = {}

    # --- Overall stats ---
    total_students = db.query(Student).count()
    total_lecturers = db.query(Lecturer).count()
    total_courses = db.query(Course).count()
    total_sections = db.query(CourseSection).count()
    auto_context["tong_quan"] = {
        "tong_sinh_vien": total_students,
        "tong_giang_vien": total_lecturers,
        "tong_mon_hoc": total_courses,
        "tong_lop_hoc_phan": total_sections,
    }

    # --- Current term ---
    current_term = db.query(Term).filter(Term.is_current == True).first()
    if current_term:
        auto_context["hoc_ky_hien_tai"] = {"id": current_term.id, "ten": current_term.name}

    # --- Students at risk / all students summary (limit 200 for context size) ---
    students = db.query(Student).order_by(Student.gpa_10.asc()).limit(200).all()
    student_rows = []
    for s in students:
        user = db.query(User).filter(User.id == s.user_id).first()
        student_rows.append({
            "ma_sv": s.student_code,
            "ho_ten": user.full_name if user else "",
            "gpa_10": round(s.gpa_10 or 0, 2),
            "gpa_4": round(s.gpa_4 or 0, 2),
            "tinh_trang": s.academic_status,
            "tin_chi_dat": s.total_credits_earned,
            "hoc_ky_hien_tai": s.current_semester,
        })
    auto_context["sinh_vien"] = student_rows

    # --- Academic status distribution ---
    from sqlalchemy import func
    status_dist = db.query(Student.academic_status, func.count(Student.id))\
        .group_by(Student.academic_status).all()
    auto_context["phan_bo_tinh_trang"] = {row[0]: row[1] for row in status_dist}

    # --- Finance summary for current term ---
    if current_term:
        summaries = db.query(StudentFinanceSummary).filter(
            StudentFinanceSummary.term_id == current_term.id
        ).all()
        if summaries:
            total_expected = sum(s.tuition_fee or 0 for s in summaries)
            total_paid = sum(s.paid_amount or 0 for s in summaries)
            total_debt = sum(s.debt_amount or 0 for s in summaries)
            auto_context["tai_chinh"] = {
                "du_kien_thu": total_expected,
                "da_thu": total_paid,
                "con_no": total_debt,
                "ty_le_thu": round(total_paid / total_expected * 100, 1) if total_expected > 0 else 0,
                "so_sv_chua_dong": len([s for s in summaries if s.status in ["pending", "overdue"]]),
            }

    # Merge with any extra context the client provides
    final_context = {**auto_context, **(request.context or {})}

    result = await gemini_service.staff_analytics_query(request.query, final_context)
    return AIQueryResponse(response=result["response"], data=result["data"])


@router.post("/ai-analytics/risk", response_model=RiskAnalysisResponse)
async def ai_analytics_risk(
    request: RiskAnalysisRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_staff_user),
):
    """AI phân tích rủi ro học vụ cho staff (toàn trường / theo lớp / theo SV)."""
    if request.student_id:
        students = db.query(Student).filter(Student.id == request.student_id).all()
    elif request.class_id:
        students = db.query(Student).filter(Student.class_admin_id == request.class_id).all()
    else:
        students = db.query(Student).all()

    students_data = []
    for s in students:
        students_data.append({
            "student_code": s.student_code,
            "full_name": s.user.full_name if s.user else "",
            "gpa_10": s.gpa_10,
            "gpa_4": s.gpa_4,
            "credits_earned": s.total_credits_earned,
            "academic_status": s.academic_status,
        })

    result = await gemini_service.analyze_student_risk(students_data)
    return RiskAnalysisResponse(
        analysis=result.get("analysis", ""),
        risk_students=result.get("risk_students", []),
        recommendations=result.get("recommendations", []),
    )
