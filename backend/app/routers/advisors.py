from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from sqlalchemy import func
from typing import List, Optional
import csv, io
from datetime import datetime, time as dtime
from app.database import get_db
from app.models.user import User
from app.models.lecturer import Lecturer
from app.models.student import Student, Enrollment, Grade
from app.models.academic import ClassAdmin, CourseSection, Term, Course, Major, Cohort
from app.models.advising import AdvisingSession, Notification
from app.models.advising_schedule import AdvisorSchedule, MeetingSlot, AdvisingMeeting, MeetingStatus, SlotStatus
from app.schemas.student import StudentProfileResponse
from app.schemas.academic import ClassAdminResponse
from app.schemas.advising import (
    AdvisingSessionCreate, AdvisingSessionResponse, NotificationResponse,
    RiskAnalysisRequest, RiskAnalysisResponse
)
from app.schemas.lecturer import NotificationCreate
from app.services.auth import get_current_user, get_advisor_user
from app.services.gemini_ai import gemini_service

router = APIRouter(prefix="/advisors", tags=["Advisors"])

@router.get("/dashboard")
async def get_dashboard(
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """Dashboard CVHT"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    advised_classes = db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()
    
    total_students = 0
    warning_students = 0
    for cls in advised_classes:
        students = db.query(Student).filter(Student.class_admin_id == cls.id).all()
        total_students += len(students)
        for s in students:
            if s.academic_status in ["warning", "probation"]:
                warning_students += 1
    
    return {
        "full_name": current_user.full_name,
        "total_classes": len(advised_classes),
        "total_students": total_students,
        "warning_students": warning_students,
        "pending_sessions": db.query(AdvisingSession).filter(
            AdvisingSession.advisor_id == lecturer.id,
            AdvisingSession.status == "open"
        ).count()
    }

@router.get("/classes", response_model=List[ClassAdminResponse])
async def get_classes(
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """DS lớp hành chính được phân công"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    classes = db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()
    
    return [ClassAdminResponse(
        id=c.id,
        code=c.code,
        name=c.name,
        cohort_id=c.cohort_id,
        major_id=c.major_id,
        advisor_id=c.advisor_id
    ) for c in classes]

@router.get("/students")
async def get_students(
    class_id: Optional[int] = None,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """DS sinh viên trong lớp"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    if class_id:
        cls = db.query(ClassAdmin).filter(
            ClassAdmin.id == class_id,
            ClassAdmin.advisor_id == lecturer.id
        ).first()
        if not cls:
            raise HTTPException(status_code=404, detail="Không tìm thấy lớp")
        students = (
            db.query(Student)
            .options(joinedload(Student.user), joinedload(Student.class_admin))
            .filter(Student.class_admin_id == class_id)
            .all()
        )
    else:
        advised_classes = db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()
        class_ids = [c.id for c in advised_classes]
        if not class_ids:
            return []
        students = (
            db.query(Student)
            .options(joinedload(Student.user), joinedload(Student.class_admin))
            .filter(Student.class_admin_id.in_(class_ids))
            .all()
        )
    
    result = []
    for s in students:
        result.append({
            "id": s.id,
            "student_code": s.student_code,
            "full_name": s.user.full_name if s.user else "",
            "email": s.user.email if s.user else "",
            "class_code": s.class_admin.code if s.class_admin else None,
            "gpa_10": s.gpa_10,
            "gpa_4": s.gpa_4,
            "credits_earned": s.total_credits_earned,
            "academic_status": s.academic_status
        })
    
    return result

@router.get("/classes/{class_id}/students")
async def get_class_students(
    class_id: int,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """DS sinh viên của lớp (path parameter version for frontend compatibility)"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    cls = db.query(ClassAdmin).filter(
        ClassAdmin.id == class_id,
        ClassAdmin.advisor_id == lecturer.id
    ).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp")
    
    students = db.query(Student).filter(Student.class_admin_id == class_id).all()
    
    result = []
    for s in students:
        result.append({
            "id": s.id,
            "student_code": s.student_code,
            "full_name": s.user.full_name if s.user else "",
            "email": s.user.email if s.user else "",
            "class_code": s.class_admin.code if s.class_admin else None,
            "gpa_10": s.gpa_10,
            "gpa_4": s.gpa_4,
            "credits_earned": s.total_credits_earned,
            "academic_status": s.academic_status
        })
    
    return result

@router.get("/students/{student_id}")
async def get_student_detail(
    student_id: int,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """Chi tiết 1 sinh viên"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")
    
    # Verify advisor has access
    if student.class_admin and student.class_admin.advisor_id != lecturer.id:
        raise HTTPException(status_code=403, detail="Không có quyền truy cập")
    
    # Get grades
    grades = db.query(Grade).filter(Grade.student_id == student.id).all()
    
    # Get enrollments
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    
    return {
        "profile": {
            "id": student.id,
            "user_id": student.user_id,
            "student_code": student.student_code,
            "full_name": student.user.full_name if student.user else "",
            "email": student.user.email if student.user else "",
            "phone": student.user.phone if student.user else "",
            "class_code": student.class_admin.code if student.class_admin else None,
            "cohort": student.cohort.code if student.cohort else "",
            "major": student.major.name if student.major else "",
            "gpa_10": student.gpa_10,
            "gpa_4": student.gpa_4,
            "credits_earned": student.total_credits_earned,
            "academic_status": student.academic_status
        },
        "grades_count": len(grades),
        "enrollments_count": len(enrollments)
    }

@router.post("/advising-sessions", response_model=AdvisingSessionResponse)
async def create_advising_session(
    session_data: AdvisingSessionCreate,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """Tạo phiên tư vấn"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    student = db.query(Student).filter(Student.id == session_data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")
    
    new_session = AdvisingSession(
        student_id=session_data.student_id,
        advisor_id=lecturer.id,
        session_type="human_advising",
        topic=session_data.topic,
        summary=session_data.summary,
        status="open"
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    
    return AdvisingSessionResponse(
        id=new_session.id,
        student_id=new_session.student_id,
        student_code=student.student_code,
        student_name=student.user.full_name if student.user else "",
        advisor_id=new_session.advisor_id,
        advisor_name=current_user.full_name,
        session_type=new_session.session_type,
        topic=new_session.topic,
        summary=new_session.summary,
        status=new_session.status,
        created_at=new_session.created_at,
        closed_at=new_session.closed_at
    )

@router.get("/advising-history", response_model=List[AdvisingSessionResponse])
async def get_advising_history(
    student_id: Optional[int] = None,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """Lịch sử tư vấn"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    query = db.query(AdvisingSession).filter(AdvisingSession.advisor_id == lecturer.id)
    
    if student_id:
        query = query.filter(AdvisingSession.student_id == student_id)
    
    sessions = query.order_by(AdvisingSession.created_at.desc()).all()
    
    result = []
    for s in sessions:
        student = s.student
        result.append(AdvisingSessionResponse(
            id=s.id,
            student_id=s.student_id,
            student_code=student.student_code if student else None,
            student_name=student.user.full_name if student and student.user else None,
            advisor_id=s.advisor_id,
            advisor_name=current_user.full_name,
            session_type=s.session_type,
            topic=s.topic,
            summary=s.summary,
            status=s.status,
            created_at=s.created_at,
            closed_at=s.closed_at
        ))
    
    return result

@router.post("/notifications")
async def send_notification(
    notification: NotificationCreate,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """Gửi cảnh báo cho sinh viên"""
    for recipient_id in notification.recipient_ids:
        new_notif = Notification(
            sender_id=current_user.id,
            recipient_id=recipient_id,
            title=notification.title,
            content=notification.content,
            notification_type="warning"
        )
        db.add(new_notif)
    
    db.commit()
    return {"message": f"Đã gửi cảnh báo cho {len(notification.recipient_ids)} sinh viên"}

@router.post("/ai-support/analyze", response_model=RiskAnalysisResponse)
async def analyze_risk(
    request: RiskAnalysisRequest,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db)
):
    """AI phân tích nguy cơ học vụ"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")
    
    # Get students data
    if request.student_id:
        students = db.query(Student).filter(Student.id == request.student_id).all()
    elif request.class_id:
        students = db.query(Student).filter(Student.class_admin_id == request.class_id).all()
    else:
        advised_classes = db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()
        class_ids = [c.id for c in advised_classes]
        students = db.query(Student).filter(Student.class_admin_id.in_(class_ids)).all()
    
    students_data = []
    for s in students:
        students_data.append({
            "student_code": s.student_code,
            "full_name": s.user.full_name if s.user else "",
            "gpa_10": s.gpa_10,
            "gpa_4": s.gpa_4,
            "credits_earned": s.total_credits_earned,
            "academic_status": s.academic_status
        })
    
    result = await gemini_service.analyze_student_risk(students_data)
    
    return RiskAnalysisResponse(
        analysis=result["analysis"],
        risk_students=result["risk_students"],
        recommendations=result["recommendations"]
    )


# ─────────────────────────────────────────────────────────────
# BẢNG ĐIỂM TOÀN LỚP
# ─────────────────────────────────────────────────────────────

@router.get("/class-grades")
async def get_class_grades(
    class_id: Optional[int] = None,
    term_id: Optional[int] = None,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Bảng điểm toàn lớp — cố vấn xem điểm tất cả SV lớp mình"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    if class_id:
        cls = db.query(ClassAdmin).filter(
            ClassAdmin.id == class_id, ClassAdmin.advisor_id == lecturer.id
        ).first()
        if not cls:
            raise HTTPException(status_code=404, detail="Không tìm thấy lớp")
        students = (
            db.query(Student)
            .options(joinedload(Student.user), joinedload(Student.class_admin))
            .filter(Student.class_admin_id == class_id)
            .all()
        )
    else:
        class_ids = [c.id for c in db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()]
        if not class_ids:
            return []
        students = (
            db.query(Student)
            .options(joinedload(Student.user), joinedload(Student.class_admin))
            .filter(Student.class_admin_id.in_(class_ids))
            .all()
        )

    if not students:
        return []

    student_ids = [s.id for s in students]

    enrollment_rows = (
        db.query(Enrollment.id, Enrollment.student_id, Enrollment.section_id)
        .filter(
            Enrollment.student_id.in_(student_ids),
            Enrollment.status.in_(["enrolled", "completed"])
        )
        .all()
    )

    section_ids = list({e.section_id for e in enrollment_rows})
    sections_map = {}
    if section_ids:
        sections_map = {
            s.id: s
            for s in db.query(CourseSection).filter(CourseSection.id.in_(section_ids)).all()
        }

    course_ids = list({s.course_id for s in sections_map.values() if s.course_id})
    term_ids = list({s.term_id for s in sections_map.values() if s.term_id})

    courses_map = {}
    if course_ids:
        courses_map = {
            c.id: c
            for c in db.query(Course).filter(Course.id.in_(course_ids)).all()
        }

    terms_map = {}
    if term_ids:
        terms_map = {
            t.id: t
            for t in db.query(Term).filter(Term.id.in_(term_ids)).all()
        }

    enrollment_ids = [e.id for e in enrollment_rows]
    grades_map = {}
    if enrollment_ids:
        grades_map = {
            g.enrollment_id: g
            for g in db.query(Grade).filter(Grade.enrollment_id.in_(enrollment_ids)).all()
        }

    enrollments_by_student = {}
    for e in enrollment_rows:
        enrollments_by_student.setdefault(e.student_id, []).append(e)

    result = []
    for s in students:
        enrollments = enrollments_by_student.get(s.id, [])

        student_grades = []
        for enr in enrollments:
            sec = sections_map.get(enr.section_id)
            if term_id and sec and sec.term_id != term_id:
                continue
            course = courses_map.get(sec.course_id) if sec else None
            term = terms_map.get(sec.term_id) if sec else None
            grade = grades_map.get(enr.id)
            student_grades.append({
                "section_id": sec.id if sec else None,
                "course_code": course.code if course else "?",
                "course_name": course.name if course else "?",
                "term_name": term.name if term else "?",
                "term_id": sec.term_id if sec else None,
                "total_score_10": grade.total_score_10 if grade else None,
                "letter_grade": grade.letter_grade if grade else None,
                "is_passed": grade.is_passed if grade else None,
            })

        result.append({
            "student_id": s.id,
            "student_code": s.student_code,
            "full_name": s.user.full_name if s.user else "",
            "class_code": s.class_admin.code if s.class_admin else "",
            "gpa_10": s.gpa_10,
            "academic_status": s.academic_status,
            "grades": student_grades,
        })

    return result


# ─────────────────────────────────────────────────────────────
# DANH SÁCH SV NGUY CƠ
# ─────────────────────────────────────────────────────────────

@router.get("/at-risk")
async def get_at_risk_students(
    risk_type: str = "all",  # all, low_gpa, warning, failed_courses
    class_id: Optional[int] = None,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Danh sách SV có nguy cơ (điểm thấp, cảnh báo, học lại)"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    class_ids = [c.id for c in db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()]
    if class_id:
        if class_id not in class_ids:
            raise HTTPException(status_code=403, detail="Không có quyền truy cập lớp này")
        class_ids = [class_id]

    if not class_ids:
        return []

    students = (
        db.query(Student)
        .options(joinedload(Student.user), joinedload(Student.class_admin))
        .filter(Student.class_admin_id.in_(class_ids))
        .all()
    )

    if not students:
        return []

    student_ids = [s.id for s in students]
    failed_counts_rows = (
        db.query(Grade.student_id, func.count(Grade.id))
        .filter(Grade.student_id.in_(student_ids), Grade.is_passed == False)
        .group_by(Grade.student_id)
        .all()
    )
    failed_counts = {sid: cnt for sid, cnt in failed_counts_rows}

    result = []
    for s in students:
        failed = failed_counts.get(s.id, 0)

        reasons = []
        if s.academic_status in ("warning", "probation", "suspended"):
            reasons.append(s.academic_status)
        if s.gpa_10 is not None and s.gpa_10 < 2.0:
            reasons.append("gpa_low")
        if failed > 0:
            reasons.append("failed_courses")

        if risk_type == "low_gpa" and "gpa_low" not in reasons:
            continue
        if risk_type == "warning" and not any(r in reasons for r in ("warning", "probation", "suspended")):
            continue
        if risk_type == "failed_courses" and "failed_courses" not in reasons:
            continue
        if not reasons:
            continue

        result.append({
            "student_id": s.id,
            "student_code": s.student_code,
            "full_name": s.user.full_name if s.user else "",
            "email": s.user.email if s.user else "",
            "class_code": s.class_admin.code if s.class_admin else "",
            "gpa_10": s.gpa_10,
            "academic_status": s.academic_status,
            "failed_courses_count": failed,
            "risk_reasons": reasons,
        })

    result.sort(key=lambda x: (x["gpa_10"] or 10))
    return result


# ─────────────────────────────────────────────────────────────
# GỬI LỜI KHUYÊN HỌC TẬP
# ─────────────────────────────────────────────────────────────

@router.post("/recommendations")
async def send_recommendation(
    body: dict,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Gửi lời khuyên / khuyến nghị học tập cho sinh viên"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    student_ids = body.get("student_ids", [])
    title = body.get("title", "Lời khuyên học tập")
    content = body.get("content", "")

    if not student_ids or not content:
        raise HTTPException(status_code=400, detail="Thiếu thông tin")

    # Verify all students belong to this advisor
    class_ids = [c.id for c in db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()]
    valid_students = db.query(Student).filter(
        Student.id.in_(student_ids),
        Student.class_admin_id.in_(class_ids),
    ).all()

    if not valid_students:
        raise HTTPException(status_code=403, detail="Không có quyền gửi cho sinh viên này")

    for s in valid_students:
        if not s.user:
            continue
        db.add(Notification(
            sender_id=current_user.id,
            recipient_id=s.user.id,
            title=title,
            content=content,
            notification_type="recommendation",
        ))
    db.commit()
    return {"message": f"Đã gửi lời khuyên cho {len(valid_students)} sinh viên"}


# ─────────────────────────────────────────────────────────────
# EXPORT BÁO CÁO (CSV)
# ─────────────────────────────────────────────────────────────

@router.get("/export/students")
async def export_students_csv(
    class_id: Optional[int] = None,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Xuất danh sách sinh viên ra CSV"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    if class_id:
        cls = db.query(ClassAdmin).filter(
            ClassAdmin.id == class_id, ClassAdmin.advisor_id == lecturer.id
        ).first()
        if not cls:
            raise HTTPException(status_code=404, detail="Không tìm thấy lớp")
        students = db.query(Student).filter(Student.class_admin_id == class_id).all()
    else:
        class_ids = [c.id for c in db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()]
        students = db.query(Student).filter(Student.class_admin_id.in_(class_ids)).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Mã SV", "Họ và tên", "Email", "Lớp", "GPA (10)", "GPA (4)", "Tín chỉ", "Tình trạng"])
    for s in students:
        writer.writerow([
            s.student_code,
            s.user.full_name if s.user else "",
            s.user.email if s.user else "",
            s.class_admin.code if s.class_admin else "",
            s.gpa_10 or 0,
            s.gpa_4 or 0,
            s.total_credits_earned or 0,
            s.academic_status or "normal",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=danh_sach_sv.csv"},
    )


@router.get("/export/grades")
async def export_grades_csv(
    class_id: Optional[int] = None,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Xuất bảng điểm ra CSV"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    class_ids = [c.id for c in db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()]
    if class_id:
        if class_id not in class_ids:
            raise HTTPException(status_code=403, detail="Không có quyền truy cập lớp này")
        class_ids = [class_id]

    students = db.query(Student).filter(Student.class_admin_id.in_(class_ids)).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Mã SV", "Họ và tên", "Lớp", "Môn học", "Mã môn", "Học kỳ", "Điểm 10", "Điểm chữ", "Đạt"])
    for s in students:
        enrollments = db.query(Enrollment).filter(
            Enrollment.student_id == s.id, Enrollment.status.in_(["enrolled", "completed"])
        ).all()
        for enr in enrollments:
            grade = db.query(Grade).filter(Grade.enrollment_id == enr.id).first()
            sec = db.query(CourseSection).filter(CourseSection.id == enr.section_id).first()
            course = db.query(Course).filter(Course.id == sec.course_id).first() if sec else None
            term = db.query(Term).filter(Term.id == sec.term_id).first() if sec else None
            writer.writerow([
                s.student_code,
                s.user.full_name if s.user else "",
                s.class_admin.code if s.class_admin else "",
                course.name if course else "",
                course.code if course else "",
                term.name if term else "",
                grade.total_score_10 if grade else "",
                grade.letter_grade if grade else "",
                "Đạt" if grade and grade.is_passed else ("Trượt" if grade else ""),
            ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=bang_diem.csv"},
    )


# ─────────────────────────────────────────────────────────────
# LỊCH TƯ VẤN (ADVISOR SCHEDULE)
# ─────────────────────────────────────────────────────────────

DAY_NAMES = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]


@router.get("/schedule")
async def get_schedule(
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Lấy lịch tư vấn định kỳ của CVHT"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    slots = (
        db.query(AdvisorSchedule)
        .filter(AdvisorSchedule.lecturer_id == lecturer.id, AdvisorSchedule.is_active == True)
        .order_by(AdvisorSchedule.day_of_week, AdvisorSchedule.start_time)
        .all()
    )

    return [
        {
            "id": s.id,
            "day_of_week": s.day_of_week,
            "day_name": DAY_NAMES[s.day_of_week] if s.day_of_week < 7 else "?",
            "start_time": s.start_time.strftime("%H:%M") if s.start_time else None,
            "end_time": s.end_time.strftime("%H:%M") if s.end_time else None,
            "location": s.location,
            "meeting_mode": s.meeting_mode,
            "slot_duration": s.slot_duration,
            "is_active": s.is_active,
        }
        for s in slots
    ]


@router.post("/schedule")
async def create_schedule(
    body: dict,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Tạo khung giờ tư vấn định kỳ"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    day = body.get("day_of_week")
    start_str = body.get("start_time")
    end_str = body.get("end_time")

    if day is None or not start_str or not end_str:
        raise HTTPException(status_code=400, detail="Thiếu thông tin lịch")

    try:
        sh, sm = map(int, start_str.split(":"))
        eh, em = map(int, end_str.split(":"))
        start_t = dtime(sh, sm)
        end_t = dtime(eh, em)
    except Exception:
        raise HTTPException(status_code=400, detail="Định dạng giờ không hợp lệ (HH:MM)")

    if end_t <= start_t:
        raise HTTPException(status_code=400, detail="Giờ kết thúc phải sau giờ bắt đầu")

    slot = AdvisorSchedule(
        lecturer_id=lecturer.id,
        day_of_week=int(day),
        start_time=start_t,
        end_time=end_t,
        location=body.get("location", ""),
        meeting_mode=body.get("meeting_mode", "in_person"),
        slot_duration=int(body.get("slot_duration", 30)),
        is_active=True,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return {"message": "Đã tạo khung giờ tư vấn", "id": slot.id}


@router.delete("/schedule/{schedule_id}")
async def delete_schedule(
    schedule_id: int,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Xóa khung giờ tư vấn định kỳ"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    slot = db.query(AdvisorSchedule).filter(
        AdvisorSchedule.id == schedule_id,
        AdvisorSchedule.lecturer_id == lecturer.id,
    ).first()
    if not slot:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch")

    slot.is_active = False
    db.commit()
    return {"message": "Đã xóa khung giờ"}


@router.get("/meetings")
async def get_meetings(
    status: Optional[str] = None,  # upcoming, past, all
    limit: int = 30,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Lấy danh sách các buổi tư vấn đã đặt lịch"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    query = (
        db.query(AdvisingMeeting)
        .join(MeetingSlot, AdvisingMeeting.slot_id == MeetingSlot.id)
        .filter(AdvisingMeeting.lecturer_id == lecturer.id)
    )

    now = datetime.utcnow()
    if status == "upcoming":
        query = query.filter(MeetingSlot.date >= now)
    elif status == "past":
        query = query.filter(MeetingSlot.date < now)

    meetings = (
        query.order_by(MeetingSlot.date.desc())
        .limit(limit)
        .all()
    )

    result = []
    for m in meetings:
        slot = m.slot
        student = db.query(Student).filter(Student.id == m.student_id).first()
        result.append({
            "id": m.id,
            "slot_date": slot.date.strftime("%Y-%m-%d") if slot else None,
            "start_time": slot.start_time.strftime("%H:%M") if slot and slot.start_time else None,
            "end_time": slot.end_time.strftime("%H:%M") if slot and slot.end_time else None,
            "location": slot.location if slot else None,
            "meeting_mode": slot.meeting_mode if slot else None,
            "status": m.status.value if m.status else None,
            "topic": m.topic,
            "meeting_type": m.meeting_type,
            "student_code": student.student_code if student else None,
            "student_name": student.user.full_name if student and student.user else None,
            "advisor_notes": m.advisor_notes,
            "follow_up_required": m.follow_up_required,
        })
    return result


@router.post("/meetings")
async def create_meeting_slot(
    body: dict,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Tạo slot tư vấn cụ thể (ad-hoc) và đặt lịch cho sinh viên"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    date_str = body.get("date")
    start_str = body.get("start_time")
    end_str = body.get("end_time")
    student_id = body.get("student_id")

    if not date_str or not start_str or not end_str or not student_id:
        raise HTTPException(status_code=400, detail="Thiếu thông tin buổi tư vấn")

    try:
        slot_date = datetime.strptime(date_str, "%Y-%m-%d")
        sh, sm = map(int, start_str.split(":"))
        eh, em = map(int, end_str.split(":"))
        start_t = dtime(sh, sm)
        end_t = dtime(eh, em)
    except Exception:
        raise HTTPException(status_code=400, detail="Định dạng ngày/giờ không hợp lệ")

    # Verify student belongs to this advisor
    class_ids = [c.id for c in db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()]
    student = db.query(Student).filter(
        Student.id == student_id,
        Student.class_admin_id.in_(class_ids),
    ).first()
    if not student:
        raise HTTPException(status_code=403, detail="Sinh viên không thuộc lớp bạn quản lý")

    # Create MeetingSlot
    slot = MeetingSlot(
        lecturer_id=lecturer.id,
        date=slot_date,
        start_time=start_t,
        end_time=end_t,
        location=body.get("location", ""),
        meeting_mode=body.get("meeting_mode", "in_person"),
        status=SlotStatus.BOOKED,
        booked_by=student_id,
        booked_at=datetime.utcnow(),
    )
    db.add(slot)
    db.flush()  # get slot.id

    # Create AdvisingMeeting
    meeting = AdvisingMeeting(
        slot_id=slot.id,
        student_id=student_id,
        lecturer_id=lecturer.id,
        status=MeetingStatus.SCHEDULED,
        topic=body.get("topic", ""),
        meeting_type=body.get("meeting_type", "academic_advising"),
        advisor_confirmed=True,
    )
    db.add(meeting)
    db.commit()

    # Notify student
    if student.user_id:
        db.add(Notification(
            sender_id=current_user.id,
            recipient_id=student.user_id,
            title="Lịch tư vấn mới",
            content=f"Cố vấn học tập đã tạo lịch tư vấn vào {slot_date.strftime('%d/%m/%Y')} lúc {start_str}–{end_str}. Chủ đề: {body.get('topic', '')}",
            notification_type="advising",
        ))
        db.commit()

    return {"message": "Đã tạo buổi tư vấn thành công", "meeting_id": meeting.id}


@router.patch("/meetings/{meeting_id}")
async def update_meeting(
    meeting_id: int,
    body: dict,
    current_user: User = Depends(get_advisor_user),
    db: Session = Depends(get_db),
):
    """Cập nhật ghi chú / trạng thái buổi tư vấn"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin CVHT")

    meeting = db.query(AdvisingMeeting).filter(
        AdvisingMeeting.id == meeting_id,
        AdvisingMeeting.lecturer_id == lecturer.id,
    ).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy buổi tư vấn")

    if "advisor_notes" in body:
        meeting.advisor_notes = body["advisor_notes"]
    if "status" in body:
        try:
            meeting.status = MeetingStatus(body["status"])
        except ValueError:
            pass
    if "follow_up_required" in body:
        meeting.follow_up_required = bool(body["follow_up_required"])

    db.commit()
    return {"message": "Đã cập nhật buổi tư vấn"}

