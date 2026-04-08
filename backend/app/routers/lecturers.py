from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from typing import List, Optional
from datetime import date, datetime
import json
import logging
from html import escape

from app.database import get_db
from app.models.user import User
from app.models.lecturer import Lecturer
from app.models.student import Student, Enrollment, Grade, Attendance
from app.models.academic import CourseSection, Course, Term
from app.models.document import Document, DocumentTag
from app.models.advising import Notification
from app.models.feedback import CourseFeedback
from app.schemas.lecturer import (
    LecturerProfileResponse, LecturerProfileUpdate,
    LecturerDashboardResponse, SectionStudentResponse, AttendanceCreate,
    AttendanceRecord, GradeListUpdate, SectionGradeResponse, NotificationCreate
)
from app.schemas.academic import CourseSectionResponse, CourseResponse
from app.schemas.document import DocumentResponse, DocumentCreate
from app.schemas.advising import ChatMessage, ChatResponse, NotificationResponse
from app.services.auth import get_current_user, get_lecturer_user
from app.services.gemini_ai import gemini_service
from app.services.rag_service import rag_service
from app.agents.orchestrator import (
    AGENT_PROFILES,
    AgentType,
    SYSTEM_PROFILE,
    lecturer_multi_agent_system,
)
from app.services.conversation_service import conversation_service
from app.services.summary_service import summary_service
from app.services.memory_service import memory_service
from app.services.email_service import email_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/lecturers", tags=["Lecturers"])


@router.get("/profile", response_model=LecturerProfileResponse)
async def get_profile(
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Lấy hồ sơ giảng viên"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    return LecturerProfileResponse(
        id=lecturer.id,
        lecturer_code=lecturer.lecturer_code,
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
        department=lecturer.department,
        title=lecturer.title,
        specialization=lecturer.specialization,
        is_advisor=lecturer.is_advisor,
    )


@router.put("/profile")
async def update_profile(
    profile_update: LecturerProfileUpdate,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Cập nhật hồ sơ giảng viên"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    update_data = profile_update.model_dump(exclude_unset=True)
    user_fields = {'email', 'phone'}
    for field in user_fields:
        if field in update_data:
            setattr(current_user, field, update_data[field])
    for field, value in update_data.items():
        if field not in user_fields:
            setattr(lecturer, field, value)
    db.commit()
    return {"message": "Cập nhật thành công"}


def background_index_document(document_id: int, file_path: str, metadata: dict, db_url: str):
    """Background task to index document for RAG"""
    from app.database import SessionLocal
    from app.models.document import Document

    db = SessionLocal()
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            logger.error(f"Document {document_id} not found for indexing")
            return

        document.index_status = 'processing'
        db.commit()

        success, message = rag_service.index_document(document_id, file_path, metadata)

        if success:
            document.vector_indexed = True
            document.index_status = 'completed'
            logger.info(f"Background indexing completed for document {document_id}")
        else:
            document.index_status = 'failed'
            logger.error(f"Background indexing failed for document {document_id}: {message}")

        db.commit()
    except Exception as e:
        logger.error(f"Background indexing error for document {document_id}: {e}")
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                document.index_status = 'failed'
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


@router.get("/dashboard", response_model=LecturerDashboardResponse)
async def get_dashboard(
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Dashboard giảng viên"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")

    current_term = db.query(Term).filter(Term.is_current == True).first()

    sections_count = 0
    total_students = 2053  # Unique students (K16-K19), not sum of enrollments

    if current_term:
        sections = db.query(CourseSection).filter(
            CourseSection.lecturer_id == lecturer.id,
            CourseSection.term_id == current_term.id
        ).all()
        sections_count = len(sections)

    return LecturerDashboardResponse(
        full_name=current_user.full_name,
        department=lecturer.department,
        title=lecturer.title,
        total_sections=sections_count,
        total_students=total_students,
        pending_attendance=0,
        pending_grades=0
    )


@router.get("/sections", response_model=List[CourseSectionResponse])
async def get_sections(
    term_id: Optional[int] = None,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """DS lớp học phần đang dạy"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    query = db.query(CourseSection).filter(CourseSection.lecturer_id == lecturer.id)
    
    if term_id:
        query = query.filter(CourseSection.term_id == term_id)
    else:
        current_term = db.query(Term).filter(Term.is_current == True).first()
        if current_term:
            query = query.filter(CourseSection.term_id == current_term.id)
    
    sections = query.options(joinedload(CourseSection.course)).all()

    def _build_section_response(s) -> CourseSectionResponse:
        course_data = None
        if s.course:
            course_data = CourseResponse(
                id=s.course.id,
                code=s.course.code,
                name=s.course.name,
                credits=s.course.credits,
                theory_periods=s.course.theory_periods or 0,
                practice_periods=s.course.practice_periods or 0,
                description=s.course.description,
                is_active=s.course.is_active,
            )
        return CourseSectionResponse(
            id=s.id,
            code=s.code,
            course_id=s.course_id,
            term_id=s.term_id,
            lecturer_id=s.lecturer_id,
            max_students=s.max_students,
            current_students=s.current_students,
            room=s.room,
            day_of_week=s.day_of_week,
            start_period=s.start_period,
            end_period=s.end_period,
            shift=s.shift,
            status=s.status,
            course=course_data,
        )

    return [_build_section_response(s) for s in sections]

@router.get("/sections/{section_id}/students", response_model=List[SectionStudentResponse])
async def get_section_students(
    section_id: int,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """DS sinh viên của lớp học phần"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    section = db.query(CourseSection).filter(
        CourseSection.id == section_id,
        CourseSection.lecturer_id == lecturer.id
    ).first()
    
    if not section:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")
    
    enrollments = db.query(Enrollment).filter(
        Enrollment.section_id == section_id,
        Enrollment.status.in_(["enrolled", "completed"])
    ).options(
        joinedload(Enrollment.student).joinedload(Student.user),
        joinedload(Enrollment.student).joinedload(Student.class_admin)
    ).all()
    
    result = []
    for e in enrollments:
        student = e.student
        user = student.user if student else None
        result.append(SectionStudentResponse(
            student_id=student.id if student else 0,
            student_code=student.student_code if student else "",
            full_name=user.full_name if user else "",
            email=user.email if user else "",
            class_code=student.class_admin.code if student and student.class_admin else None
        ))
    
    return result

@router.get("/attendance/{section_id}", response_model=List[AttendanceRecord])
async def get_attendance(
    section_id: int,
    session_date: Optional[date] = None,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Lấy điểm danh của lớp học phần"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    section = db.query(CourseSection).filter(
        CourseSection.id == section_id,
        CourseSection.lecturer_id == lecturer.id
    ).first()
    
    if not section:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")
    
    query = db.query(Attendance).filter(Attendance.section_id == section_id)
    if session_date:
        query = query.filter(Attendance.session_date == session_date)
    
    attendances = query.all()

    if not attendances:
        return []

    student_ids = list({a.student_id for a in attendances})
    students = db.query(Student).filter(Student.id.in_(student_ids)).options(
        joinedload(Student.user)
    ).all()
    student_map = {s.id: s for s in students}
    
    result = []
    for a in attendances:
        student = student_map.get(a.student_id)
        if student:
            result.append(AttendanceRecord(
                student_id=student.id,
                student_code=student.student_code,
                full_name=student.user.full_name if student.user else "",
                status=a.status,
                note=a.note
            ))
    
    return result

@router.post("/attendance")
async def create_attendance(
    attendance_data: AttendanceCreate,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Điểm danh và tự động cảnh báo sinh viên vắng mặt"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    section = db.query(CourseSection).filter(
        CourseSection.id == attendance_data.section_id,
        CourseSection.lecturer_id == lecturer.id
    ).first()
    
    if not section:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")
    
    student_ids = [att["student_id"] for att in attendance_data.attendances]
    existing_rows = db.query(Attendance).filter(
        Attendance.section_id == attendance_data.section_id,
        Attendance.session_date == attendance_data.session_date,
        Attendance.student_id.in_(student_ids)
    ).all()
    existing_map = {row.student_id: row for row in existing_rows}

    absent_student_ids = set()

    for att in attendance_data.attendances:
        student_id = att["student_id"]
        incoming_status = str(att.get("status", "present")).lower()
        existing = existing_map.get(student_id)
        
        if existing:
            existing.status = incoming_status
            existing.note = att.get("note")
        else:
            new_att = Attendance(
                section_id=attendance_data.section_id,
                student_id=student_id,
                session_date=attendance_data.session_date,
                session_number=attendance_data.session_number,
                status=incoming_status,
                note=att.get("note"),
                recorded_by=current_user.id
            )
            db.add(new_att)

        # Cảnh báo cho toàn bộ sinh viên vắng ở lần lưu này (giống nút cảnh báo vắng thủ công)
        if incoming_status == "absent":
            absent_student_ids.add(student_id)

    default_alert_settings = {
        "alert_send_email": True,
        "alert_send_notification": True,
    }
    lecturer_alert_settings = {
        **default_alert_settings,
        **_alert_settings.get(current_user.id, {}),
    }

    auto_notifications_created = 0
    auto_emails_sent = 0
    auto_email_candidates = 0
    auto_email_failed = 0
    auto_missing_email = 0
    auto_alerted_absent = len(absent_student_ids)
    email_payloads = []

    if absent_student_ids:
        section_label = (
            f"{section.course.name} ({section.code})"
            if section and section.course
            else (section.code if section else f"Lớp #{attendance_data.section_id}")
        )
        session_date_label = attendance_data.session_date.strftime("%d/%m/%Y")

        absent_students = db.query(Student).options(
            joinedload(Student.user)
        ).filter(Student.id.in_(list(absent_student_ids))).all()

        for student in absent_students:
            student_user = student.user if student else None
            if not student_user:
                continue

            title = f"⚠️ Cảnh báo vắng học - {section_label}"
            content = (
                f"Kính gửi {student_user.full_name},\n\n"
                f"Bạn đã được ghi nhận vắng mặt ở buổi học ngày {session_date_label}"
                f" (buổi {attendance_data.session_number}) của lớp học phần {section_label}.\n\n"
                "Vui lòng liên hệ giảng viên phụ trách để bổ sung thông tin (nếu có) và theo dõi chuyên cần."
            )

            if lecturer_alert_settings.get("alert_send_notification", True):
                db.add(Notification(
                    sender_id=current_user.id,
                    recipient_id=student_user.id,
                    title=title,
                    content=content,
                    notification_type="warning",
                ))
                auto_notifications_created += 1

            if lecturer_alert_settings.get("alert_send_email", True):
                if student_user.email:
                    auto_email_candidates += 1
                    email_payloads.append({
                        "email": student_user.email,
                        "name": student_user.full_name,
                        "section_label": section_label,
                        "session_date_label": session_date_label,
                        "session_number": attendance_data.session_number,
                        "title": title,
                        "content": content,
                    })
                else:
                    auto_missing_email += 1
    
    db.commit()

    for item in email_payloads:
        html_content = f"""
        <div style=\"font-family:Arial,sans-serif;max-width:640px;margin:auto\">
          <div style=\"background:#b91c1c;padding:16px 20px;border-radius:8px 8px 0 0\">
            <h2 style=\"color:#fff;margin:0;font-size:18px\">⚠️ Cảnh báo vắng học</h2>
            <p style=\"color:#fecaca;margin:6px 0 0 0;font-size:13px\">{escape(item['section_label'])}</p>
          </div>
          <div style=\"border:1px solid #e5e7eb;border-top:none;border-radius:0 0 8px 8px;padding:18px 20px\">
            <p>Kính gửi <strong>{escape(item['name'])}</strong>,</p>
            <p style=\"line-height:1.6\">Bạn đã được ghi nhận <strong>vắng mặt</strong> ở buổi học ngày <strong>{escape(item['session_date_label'])}</strong> (buổi {item['session_number']}).</p>
            <p style=\"line-height:1.6\">Lớp học phần: <strong>{escape(item['section_label'])}</strong>.</p>
            <div style=\"background:#fef2f2;border:1px solid #fecaca;border-radius:6px;padding:12px;margin:12px 0\">
              <p style=\"margin:0;color:#991b1b;font-size:13px\">Vui lòng liên hệ giảng viên phụ trách để bổ sung thông tin (nếu có) và theo dõi chuyên cần.</p>
            </div>
          </div>
        </div>
        """

        sent = await email_service.send_email_async(
            [item["email"]],
            item["title"],
            item["content"],
            html_content,
        )
        if sent:
            auto_emails_sent += 1
        else:
            auto_email_failed += 1

    return {
        "message": "Điểm danh thành công",
        "auto_alerted_absent": auto_alerted_absent,
        "auto_notifications_created": auto_notifications_created,
        "auto_emails_sent": auto_emails_sent,
        "auto_email_candidates": auto_email_candidates,
        "auto_email_failed": auto_email_failed,
        "auto_missing_email": auto_missing_email,
    }

@router.get("/grades/{section_id}", response_model=List[SectionGradeResponse])
async def get_grades(
    section_id: int,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Lấy điểm lớp học phần"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")
    
    section = db.query(CourseSection).filter(
        CourseSection.id == section_id,
        CourseSection.lecturer_id == lecturer.id
    ).first()
    
    if not section:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")
    
    enrollments = db.query(Enrollment).filter(
        Enrollment.section_id == section_id,
        Enrollment.status.in_(["enrolled", "completed"])
    ).options(
        joinedload(Enrollment.student).joinedload(Student.user),
        joinedload(Enrollment.grade)
    ).all()
    
    result = []
    for e in enrollments:
        student = e.student
        grade = e.grade
        result.append(SectionGradeResponse(
            enrollment_id=e.id,
            student_code=student.student_code if student else "",
            full_name=student.user.full_name if student and student.user else "",
            attendance_score=grade.attendance_score if grade else None,
            midterm1_score=grade.midterm1_score if grade else None,
            midterm2_score=grade.midterm2_score if grade else None,
            final_score=grade.final_score if grade else None,
            total_score_10=grade.total_score_10 if grade else None,
            letter_grade=grade.letter_grade if grade else None
        ))
    
    return result


def _build_grade_feedback_payload(
    *,
    student_name: str,
    course_name: str,
    section_code: str,
    attendance_score: Optional[float],
    midterm1_score: Optional[float],
    midterm2_score: Optional[float],
    final_score: Optional[float],
    total_score_10: Optional[float],
) -> dict:
    """Build richer student-facing feedback content for both in-app and email channels."""
    has_cc_gk = attendance_score is not None and midterm1_score is not None
    has_cc_gk_ck = has_cc_gk and final_score is not None and total_score_10 is not None

    if not has_cc_gk:
        return {"should_send": False}

    def _fmt(value: Optional[float]) -> str:
        if value is None:
            return "-"
        return f"{value:.1f}"

    stage_label = "CC + GK + CK" if has_cc_gk_ck else "CC + GK"
    gk_values = [float(midterm1_score)]
    if midterm2_score is not None:
        gk_values.append(float(midterm2_score))
    gk_progress = sum(gk_values) / len(gk_values)

    def _required_final(target_total: float) -> Optional[float]:
        required = (target_total - float(attendance_score or 0) * 0.1 - float(midterm1_score or 0) * 0.3) / 0.6
        if required > 10:
            return None
        return round(max(required, 0), 2)

    if has_cc_gk_ck:
        score_ref = float(total_score_10 or 0)
        if score_ref < 4.0:
            level = "nguy_hiểm"
            title = f"Cảnh báo khẩn: Kết quả {course_name} đang ở mức nguy hiểm"
            status_text = "Điểm tổng kết hiện dưới ngưỡng qua môn. Cần can thiệp ngay trong 7 ngày tới."
            action_items = [
                "Đặt lịch trao đổi với giảng viên trong 48 giờ để xác định phần kiến thức hổng.",
                "Mỗi ngày tối thiểu 2 phiên học 60 phút: 1 phiên ôn lý thuyết, 1 phiên làm bài tập có chữa chi tiết.",
                "Tổng hợp lại lỗi sai theo từng chủ đề và tự kiểm tra lại sau 3 ngày.",
                "Nếu học phần còn cơ hội cải thiện, ưu tiên các đầu điểm còn lại có trọng số cao nhất.",
            ]
        elif score_ref < 5.5:
            level = "báo_động"
            title = f"Cảnh báo: Kết quả {course_name} đang ở mức báo động"
            status_text = "Kết quả chưa an toàn, nguy cơ giảm GPA nếu không cải thiện sớm."
            action_items = [
                "Tăng thời lượng ôn tập lên ít nhất 10-12 giờ/tuần cho học phần này.",
                "Mỗi tuần làm tối thiểu 2 đề tổng hợp và ghi lại 5 lỗi sai lặp lại nhiều nhất.",
                "Theo dõi chuyên cần và nộp đầy đủ bài để tránh mất điểm thành phần.",
                "Liên hệ giảng viên để xin danh sách chuyên đề cần ưu tiên trong 2 tuần tới.",
            ]
        elif score_ref < 7.0:
            level = "cần_cải_thiện"
            title = f"Nhắc nhở cải thiện kết quả học tập môn {course_name}"
            status_text = "Kết quả ở mức đạt, nhưng còn dư địa để nâng điểm và cải thiện GPA."
            action_items = [
                "Duy trì lịch học 5 buổi/tuần, mỗi buổi 60-90 phút cho phần kiến thức nền.",
                "Mỗi tuần hoàn thành ít nhất 1 đề tổng hợp đúng thời gian như thi thật.",
                "Tập trung cải thiện các phần mất điểm nhiều nhất trong bài trước.",
                "Mục tiêu kỳ tới: tăng tối thiểu 0.5-1.0 điểm ở các học phần cùng nhóm kiến thức.",
            ]
        else:
            level = "tốt"
            title = f"Ghi nhận tích cực môn {course_name}"
            status_text = "Kết quả tốt, cần duy trì phong độ để tiếp tục đạt mức cao ở các học phần tiếp theo."
            action_items = [
                "Tiếp tục giữ chuyên cần và tiến độ học tập như hiện tại.",
                "Dành thêm 1 buổi/tuần để mở rộng kiến thức nâng cao hoặc làm đề khó.",
                "Đặt mục tiêu cho học phần kế tiếp: duy trì điểm tổng kết >= 7.5.",
                "Chia sẻ phương pháp học hiệu quả với bạn cùng lớp để củng cố lại kiến thức.",
            ]
    else:
        # Early warning from component scores (CC + GK)
        progress_score = float(attendance_score or 0) * 0.3 + gk_progress * 0.7
        required_for_pass = _required_final(4.0)
        required_for_kha = _required_final(7.0)

        if progress_score < 4.5:
            level = "nguy_hiểm"
            title = f"Cảnh báo sớm: {course_name} đang ở mức nguy hiểm"
            status_text = "Điểm thành phần thấp, nguy cơ cao không đạt nếu không thay đổi kế hoạch học ngay."
            action_items = [
                "Trong 3 ngày tới, hoàn thành danh sách chủ đề yếu và gửi giảng viên để được định hướng học bù.",
                "Tăng chuyên cần lên mức tối đa và hoàn thành đầy đủ bài tập được giao.",
                "Mỗi ngày làm ít nhất 15-20 câu hỏi vận dụng cho từng chủ đề yếu.",
                (
                    f"Mục tiêu CK tối thiểu để qua môn: {required_for_pass:.2f}."
                    if required_for_pass is not None
                    else "Với mặt bằng hiện tại, mục tiêu qua môn đang rất khó; cần xin kế hoạch cứu điểm cụ thể từ giảng viên."
                ),
            ]
        elif progress_score < 6.0:
            level = "báo_động"
            title = f"Cảnh báo sớm: {course_name} đang ở mức báo động"
            status_text = "Điểm CC/GK chưa an toàn, cần tăng tốc trước giai đoạn cuối kỳ."
            action_items = [
                "Lập kế hoạch ôn tập theo tuần: 2 buổi lý thuyết + 2 buổi bài tập + 1 buổi đề tổng hợp.",
                "Ưu tiên phần kiến thức có tần suất xuất hiện cao trong đề thi trước.",
                "Theo dõi tiến bộ hàng tuần bằng điểm mini-test tự làm.",
                (
                    f"Mục tiêu CK để đạt mức khá (7.0): {required_for_kha:.2f}."
                    if required_for_kha is not None
                    else "Mục tiêu đạt mức khá đang cao; ưu tiên trước mục tiêu qua môn ổn định."
                ),
            ]
        else:
            level = "tốt"
            title = f"Tiến độ tốt ở giai đoạn {stage_label} môn {course_name}"
            status_text = "Tiến độ hiện tại tích cực, có khả năng đạt kết quả cao nếu giữ nhịp học ổn định."
            action_items = [
                "Duy trì lịch học đều đặn và tiếp tục giữ chuyên cần.",
                "Mỗi tuần làm 1 đề mô phỏng thi thật để duy trì phản xạ làm bài.",
                "Bổ sung thêm bài tập nâng cao ở các chuyên đề điểm mạnh.",
                (
                    f"Mục tiêu CK để giữ mức khá (7.0): {required_for_kha:.2f}."
                    if required_for_kha is not None
                    else "Mục tiêu điểm cuối kỳ rất thuận lợi; tiếp tục phát huy để tối ưu tổng kết."
                ),
            ]

    notification_type = "warning" if level in {"nguy_hiểm", "báo_động"} else "reminder"
    score_line = f"CC: {_fmt(attendance_score)} | GK1: {_fmt(midterm1_score)}"
    if midterm2_score is not None:
        score_line += f" | GK2: {_fmt(midterm2_score)}"
    if final_score is not None:
        score_line += f" | CK: {_fmt(final_score)}"
    if total_score_10 is not None:
        score_line += f" | Tổng kết: {_fmt(total_score_10)}"

    plan_text = "\n".join([f"- {item}" for item in action_items])
    checklist_html = "".join([f"<li style=\"margin:6px 0\">{escape(item)}</li>" for item in action_items])

    plain_content = (
        f"Kính gửi {student_name},\n\n"
        f"Giảng viên vừa cập nhật điểm {stage_label} cho học phần {course_name} ({section_code}).\n"
        f"{score_line}\n\n"
        f"Đánh giá hiện tại: {title}.\n"
        f"Tình trạng: {status_text}\n\n"
        "Kế hoạch cải thiện cụ thể:\n"
        f"{plan_text}\n\n"
        "Vui lòng theo dõi thêm trên hệ thống và chủ động liên hệ giảng viên khi cần hỗ trợ."
    )

    html_content = f"""
    <div style=\"font-family:Arial,sans-serif;max-width:640px;margin:auto\">
      <div style=\"background:#0f766e;padding:16px 20px;border-radius:8px 8px 0 0\">
        <h2 style=\"color:#fff;margin:0;font-size:18px\">Cập nhật điểm học phần</h2>
        <p style=\"color:#ccfbf1;margin:6px 0 0 0;font-size:13px\">{escape(course_name)} ({escape(section_code)})</p>
      </div>
      <div style=\"border:1px solid #e5e7eb;border-top:none;border-radius:0 0 8px 8px;padding:18px 20px\">
        <p>Kính gửi <strong>{escape(student_name)}</strong>,</p>
        <p>Giảng viên vừa cập nhật điểm <strong>{stage_label}</strong> cho học phần của em.</p>
        <p style=\"background:#f8fafc;border:1px solid #e2e8f0;padding:10px 12px;border-radius:6px\">{escape(score_line)}</p>
        <p><strong>Đánh giá hiện tại:</strong> {escape(title)}</p>
                <p><strong>Tình trạng:</strong> {escape(status_text)}</p>
                <div style="background:#f8fafc;border:1px solid #e2e8f0;padding:12px 14px;border-radius:6px">
                    <p style="margin:0 0 8px 0"><strong>Kế hoạch cải thiện cụ thể:</strong></p>
                    <ul style="margin:0 0 0 18px;padding:0">
                        {checklist_html}
                    </ul>
                </div>
        <p style=\"margin-top:16px;color:#6b7280;font-size:13px\">Vui lòng theo dõi thêm trên hệ thống và chủ động liên hệ giảng viên khi cần hỗ trợ.</p>
      </div>
    </div>
    """

    return {
        "should_send": True,
        "title": title,
        "notification_type": notification_type,
        "plain_content": plain_content,
        "email_subject": f"[EduConnect] {title}",
        "email_plain": plain_content,
        "email_html": html_content,
    }

@router.put("/grades")
async def update_grades(
    grades_data: GradeListUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Cập nhật điểm và kích hoạt Agent tự động quét rủi ro"""
    from app.services.opportunity_detector import opportunity_detector
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")

    alert_payloads: List[dict] = []
    notifications_created = 0
    
    for grade_update in grades_data.grades:
        enrollment = db.query(Enrollment).filter(Enrollment.id == grade_update.enrollment_id).first()
        if not enrollment:
            continue
        
        section = enrollment.section
        if not section or section.lecturer_id != lecturer.id:
            continue
        
        grade = enrollment.grade
        if not grade:
            grade = Grade(
                student_id=enrollment.student_id,
                enrollment_id=enrollment.id
            )
            db.add(grade)

        prev_attendance = grade.attendance_score
        prev_midterm1 = grade.midterm1_score
        prev_midterm2 = grade.midterm2_score
        prev_final = grade.final_score
        
        if grade_update.attendance_score is not None:
            grade.attendance_score = grade_update.attendance_score
        if grade_update.midterm1_score is not None:
            grade.midterm1_score = grade_update.midterm1_score
        if grade_update.midterm2_score is not None:
            grade.midterm2_score = grade_update.midterm2_score
        if grade_update.midterm3_score is not None:
            grade.midterm3_score = grade_update.midterm3_score
        if grade_update.final_score is not None:
            grade.final_score = grade_update.final_score

        changed = (
            prev_attendance != grade.attendance_score
            or prev_midterm1 != grade.midterm1_score
            or prev_midterm2 != grade.midterm2_score
            or prev_final != grade.final_score
        )
        
        # Calculate total score
        scores = [
            grade.attendance_score or 0,
            grade.midterm1_score or 0,
            grade.final_score or 0
        ]
        if all(s is not None for s in [grade.attendance_score, grade.midterm1_score, grade.final_score]):
            grade.total_score_10 = round(
                grade.attendance_score * 0.1 +
                grade.midterm1_score * 0.3 +
                grade.final_score * 0.6, 2
            )
            
            # Convert to 4.0 scale (Vietnamese MOET standard)
            if grade.total_score_10 >= 9.0:
                grade.total_score_4 = 4.0
                grade.letter_grade = "A+"
            elif grade.total_score_10 >= 8.5:
                grade.total_score_4 = 4.0
                grade.letter_grade = "A"
            elif grade.total_score_10 >= 8.0:
                grade.total_score_4 = 3.5
                grade.letter_grade = "B+"
            elif grade.total_score_10 >= 7.0:
                grade.total_score_4 = 3.0
                grade.letter_grade = "B"
            elif grade.total_score_10 >= 6.5:
                grade.total_score_4 = 2.5
                grade.letter_grade = "C+"
            elif grade.total_score_10 >= 5.5:
                grade.total_score_4 = 2.0
                grade.letter_grade = "C"
            elif grade.total_score_10 >= 5.0:
                grade.total_score_4 = 1.5
                grade.letter_grade = "D+"
            elif grade.total_score_10 >= 4.0:
                grade.total_score_4 = 1.0
                grade.letter_grade = "D"
            else:
                grade.total_score_4 = 0.0
                grade.letter_grade = "F"
            
            grade.is_passed = grade.total_score_10 >= 4.0
            
            # 🤖 FULL AGENTIC TRIGGER: Kích hoạt Agent kiểm tra ngay lập tức cho sinh viên này
            # Background task để không làm chậm việc lưu điểm của giảng viên
            background_tasks.add_task(opportunity_detector.detect_for_student, db, enrollment.student_id)

        # Auto send warning/encouragement right after grade update for CC+GK or CC+GK+CK.
        if changed and grade.attendance_score is not None and grade.midterm1_score is not None:
            student = enrollment.student
            student_user = student.user if student else None
            course_name = section.course.name if section and section.course else "học phần"
            section_code = section.code if section else ""

            if student and student_user:
                feedback_payload = _build_grade_feedback_payload(
                    student_name=student_user.full_name or "Sinh viên",
                    course_name=course_name,
                    section_code=section_code,
                    attendance_score=grade.attendance_score,
                    midterm1_score=grade.midterm1_score,
                    midterm2_score=grade.midterm2_score,
                    final_score=grade.final_score,
                    total_score_10=grade.total_score_10,
                )
                if feedback_payload.get("should_send"):
                    db.add(Notification(
                        sender_id=current_user.id,
                        recipient_id=student_user.id,
                        title=feedback_payload["title"],
                        content=feedback_payload["plain_content"],
                        notification_type=feedback_payload["notification_type"],
                    ))
                    notifications_created += 1
                    if student_user.email:
                        alert_payloads.append(
                            {
                                "email": student_user.email,
                                "subject": feedback_payload["email_subject"],
                                "plain": feedback_payload["email_plain"],
                                "html": feedback_payload["email_html"],
                            }
                        )
    
    db.commit()

    emails_sent = 0
    for payload in alert_payloads:
        sent = await email_service.send_email_async(
            [payload["email"]],
            payload["subject"],
            payload["plain"],
            payload["html"],
        )
        if sent:
            emails_sent += 1

    return {
        "message": "Cập nhật điểm thành công. AI Agent đang phân tích tác động học vụ...",
        "notifications_created": notifications_created,
        "emails_sent": emails_sent,
    }

@router.get("/documents", response_model=List[DocumentResponse])
async def get_documents(
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """DS tài liệu của giảng viên"""
    documents = db.query(Document).filter(
        Document.uploaded_by == current_user.id
    ).order_by(Document.created_at.desc()).all()
    
    return [DocumentResponse(
        id=d.id,
        title=d.title,
        description=d.description,
        category=d.category,
        course_id=d.course_id,
        major_id=d.major_id,
        is_public=d.is_public,
        file_path=d.file_path,
        file_type=d.file_type,
        file_size=d.file_size,
        uploaded_by=d.uploaded_by,
        vector_indexed=d.vector_indexed,
        index_status=d.index_status,
        created_at=d.created_at,
        tags=[t.tag for t in d.tags] if d.tags else []
    ) for d in documents]

@router.post("/documents/upload", response_model=DocumentResponse)
async def upload_document_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(None),
    description: str = Form(None),
    category: str = Form("lecture"),
    is_public: str = Form("true"),
    tags: str = Form(None),
    auto_index: str = Form("true"),  # New parameter for auto indexing
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Upload tài liệu với file và tự động index cho RAG"""
    import os
    import json
    from pathlib import Path
    
    logger.info(f"Document upload: file={file.filename}, user={current_user.id}")
    
    # Check file type
    from app.services.document_processor import document_processor
    file_extension = os.path.splitext(file.filename)[1].lower()
    if not document_processor.is_supported(file.filename):
        supported = ', '.join(document_processor.get_supported_extensions())
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_extension}. Supported: {supported}"
        )
    
    # Create uploads directory if not exists
    upload_dir = Path("uploads/documents")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    file_name = f"{current_user.id}_{int(datetime.now().timestamp())}_{file.filename}"
    file_path = upload_dir / file_name
    
    # Save file
    try:
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
    except Exception as e:
        logger.error(f"Error saving file: {e}")
        raise HTTPException(status_code=500, detail="Error saving file")
    
    # Parse tags
    tag_list = []
    if tags:
        try:
            tag_list = json.loads(tags)
        except:
            tag_list = [t.strip() for t in tags.split(',') if t.strip()]
    
    # Parse booleans
    is_public_bool = is_public.lower() in ('true', '1', 'yes') if isinstance(is_public, str) else is_public
    auto_index_bool = auto_index.lower() in ('true', '1', 'yes') if isinstance(auto_index, str) else auto_index
    
    # Create document record
    new_doc = Document(
        title=title or file.filename,
        description=description,
        category=category,
        is_public=is_public_bool,
        file_path=str(file_path),
        file_type=file.content_type,
        file_size=len(content),
        uploaded_by=current_user.id,
        vector_indexed=False,
        index_status='pending' if auto_index_bool else 'skipped'
    )
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)
    
    # Add tags
    if tag_list:
        for tag in tag_list:
            db.add(DocumentTag(document_id=new_doc.id, tag=tag))
        db.commit()
    
    # Auto-index in background if enabled
    if auto_index_bool:
        metadata = {
            "title": new_doc.title,
            "category": new_doc.category,
            "course_id": new_doc.course_id,
            "major_id": new_doc.major_id,
            "uploaded_by": new_doc.uploaded_by,
            "is_public": new_doc.is_public,
            "tags": tag_list,
        }
        background_tasks.add_task(
            background_index_document,
            new_doc.id,
            str(file_path),
            metadata,
            str(db.get_bind().url)
        )
        logger.info(f"Scheduled background indexing for document {new_doc.id}")
    
    return DocumentResponse(
        id=new_doc.id,
        title=new_doc.title,
        description=new_doc.description,
        category=new_doc.category,
        course_id=new_doc.course_id,
        major_id=new_doc.major_id,
        is_public=new_doc.is_public,
        file_path=new_doc.file_path,
        file_type=new_doc.file_type,
        file_size=new_doc.file_size,
        uploaded_by=new_doc.uploaded_by,
        vector_indexed=new_doc.vector_indexed,
        index_status=new_doc.index_status,
        created_at=new_doc.created_at,
        tags=tag_list
    )

@router.post("/documents", response_model=DocumentResponse)
async def create_document_metadata(
    document: DocumentCreate,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Tạo document metadata (không có file)"""
    new_doc = Document(
        title=document.title,
        description=document.description,
        category=document.category,
        course_id=document.course_id,
        major_id=document.major_id,
        is_public=document.is_public,
        uploaded_by=current_user.id
    )
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)
    
    if document.tags:
        for tag in document.tags:
            db.add(DocumentTag(document_id=new_doc.id, tag=tag))
        db.commit()
    
    return DocumentResponse(
        id=new_doc.id,
        title=new_doc.title,
        description=new_doc.description,
        category=new_doc.category,
        course_id=new_doc.course_id,
        major_id=new_doc.major_id,
        is_public=new_doc.is_public,
        file_path=new_doc.file_path,
        file_type=new_doc.file_type,
        file_size=new_doc.file_size,
        uploaded_by=new_doc.uploaded_by,
        created_at=new_doc.created_at,
        tags=document.tags or []
    )

@router.post("/documents/{document_id}/index")
async def index_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Trigger document indexing for RAG"""
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.uploaded_by == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not document.file_path:
        raise HTTPException(status_code=400, detail="Document has no file")
    
    # Check if already indexed
    if document.vector_indexed and document.index_status == 'completed':
        return {"message": "Document already indexed", "status": "completed"}
    
    # Check if currently processing
    if document.index_status == 'processing':
        return {"message": "Document indexing in progress", "status": "processing"}
    
    # Prepare metadata
    tag_list = [t.tag for t in document.tags] if document.tags else []
    metadata = {
        "title": document.title,
        "category": document.category,
        "course_id": document.course_id,
        "major_id": document.major_id,
        "uploaded_by": document.uploaded_by,
        "is_public": document.is_public,
        "tags": tag_list,
    }
    
    # Update status
    document.index_status = 'processing'
    db.commit()
    
    # Index in background
    background_tasks.add_task(
        background_index_document,
        document.id,
        document.file_path,
        metadata,
        str(db.get_bind().url)
    )
    
    return {"message": "Document indexing started", "status": "processing"}

@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Xóa tài liệu"""
    import os
    from pathlib import Path
    
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.uploaded_by == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Remove from vector store
    rag_service.remove_document(document_id)
    
    # Delete file if exists
    if document.file_path and os.path.exists(document.file_path):
        try:
            os.remove(document.file_path)
        except Exception as e:
            print(f"Error deleting file: {e}")
    
    # Delete tags
    db.query(DocumentTag).filter(DocumentTag.document_id == document_id).delete()
    
    # Delete document
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}

@router.get("/notifications", response_model=List[NotificationResponse])
async def get_sent_notifications(
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Thông báo đã gửi"""
    notifications = db.query(Notification).filter(
        Notification.sender_id == current_user.id
    ).order_by(Notification.created_at.desc()).limit(50).all()
    
    return [NotificationResponse(
        id=n.id,
        sender_name=current_user.full_name,
        title=n.title,
        content=n.content,
        notification_type=n.notification_type,
        is_read=n.is_read,
        created_at=n.created_at
    ) for n in notifications]

@router.post("/notifications")
async def send_notification(
    notification: NotificationCreate,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Gửi thông báo cho sinh viên"""
    for recipient_id in notification.recipient_ids:
        new_notif = Notification(
            sender_id=current_user.id,
            recipient_id=recipient_id,
            title=notification.title,
            content=notification.content,
            notification_type=notification.notification_type
        )
        db.add(new_notif)
    
    db.commit()
    return {"message": f"Đã gửi thông báo cho {len(notification.recipient_ids)} người"}

@router.post("/ai-assistant/chat", response_model=ChatResponse)
async def chat_ai_assistant(
    chat_message: ChatMessage,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Chat AI trợ giảng"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    
    lecturer_info = {
        "full_name": current_user.full_name,
        "department": lecturer.department if lecturer else "",
        "title": lecturer.title if lecturer else ""
    }
    
    conversation_session = conversation_service.get_or_create_session(
        db,
        user_id=current_user.id,
        role="lecturer_ai",
        lecturer_id=lecturer.id if lecturer else None,
        title="AI Trợ giảng",
        session_id=chat_message.session_id,  # Pass session_id from request
    )
    conversation_context = await conversation_service.prepare_context(
        db, conversation_session, summary_service=summary_service
    )
    memories = memory_service.retrieve_memories(
        db, user_id=current_user.id, query=chat_message.message, limit=5
    )
    memory_snippets = [mem.content for mem in memories]
    
    context = {
        "lecturer_info": lecturer_info,
        "user_info": {
            "user_id": current_user.id,
            "lecturer_id": lecturer.id if lecturer else None,
            "full_name": current_user.full_name,
        },
        "conversation_history": conversation_context.history,
        "conversation_summary": conversation_context.summary,
        "long_term_memories": memory_snippets,
    }
    
    result = await lecturer_multi_agent_system.process(
        message=chat_message.message,
        context=context,
        preferred_agent=chat_message.preferred_agent,
    )
    
    agent_profile = result.get("agent_profile") or AGENT_PROFILES.get(AgentType.GENERAL)
    system_profile = result.get("system_profile", SYSTEM_PROFILE)
    routing_mode = result.get("routing_mode")
    agent_used = result["agent_used"]
    response_text = result["response"]
    
    user_msg = conversation_service.append_message(
        db,
        conversation_session,
        role="user",
        content=chat_message.message,
        agent_type=agent_used,
    )
    assistant_msg = conversation_service.append_message(
        db,
        conversation_session,
        role="assistant",
        content=response_text,
        agent_type=agent_used,
        agent_name=agent_profile.get("display_name") if agent_profile else None,
        metadata={
            "routing_mode": routing_mode,
            "system_agent": system_profile.get("display_name") if system_profile else None,
        },
    )
    
    await memory_service.maybe_extract_and_store(
        db,
        user_id=current_user.id,
        user_message=chat_message.message,
        assistant_message=response_text,
        source_message_id=assistant_msg.id,
    )
    db.commit()
    
    return ChatResponse(
        response=response_text,
        session_id=conversation_session.id,
        agent_type=agent_used,
        agent_profile=agent_profile,
        system_profile=system_profile,
        routing_mode=routing_mode,
        suggestions=None
    )

@router.post("/ai-assistant/chat/stream")
async def chat_ai_assistant_stream(
    chat_message: ChatMessage,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Streaming chat AI trợ giảng với ReAct process visualization"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()

    if not chat_message.message or not chat_message.message.strip():
        raise HTTPException(status_code=400, detail="Tin nhắn không được để trống")
    if len(chat_message.message) > 5000:
        raise HTTPException(status_code=400, detail="Tin nhắn quá dài (tối đa 5000 ký tự)")

    # Store user info before session might close
    user_id = current_user.id
    user_full_name = current_user.full_name
    
    lecturer_info = {
        "full_name": user_full_name,
        "department": lecturer.department if lecturer else "",
        "title": lecturer.title if lecturer else "",
        "specialization": lecturer.specialization if lecturer else "",
    }
    
    lecturer_id = lecturer.id if lecturer else None

    conversation_session = conversation_service.get_or_create_session(
        db,
        user_id=user_id,
        role="lecturer_ai",
        lecturer_id=lecturer_id,
        title="AI Trợ giảng",
        session_id=chat_message.session_id,  # Pass session_id from request
    )

    async def event_generator():
        try:
            conversation_context = await conversation_service.prepare_context(
                db, conversation_session, summary_service=summary_service
            )
            memories = memory_service.retrieve_memories(
                db, user_id=user_id, query=chat_message.message, limit=5
            )
            memory_snippets = [mem.content for mem in memories]

            context = {
                "lecturer_info": lecturer_info,
                "user_info": {
                    "user_id": user_id,
                    "lecturer_id": lecturer_id,
                    "full_name": user_full_name,
                },
                "conversation_history": conversation_context.history,
                "conversation_summary": conversation_context.summary,
                "long_term_memories": memory_snippets,
            }

            yield f"data: {json.dumps({'type': 'start', 'message': 'Đang xử lý câu hỏi...'}, ensure_ascii=False)}\n\n"

            final_answer = ""
            agent_used = "general"
            agent_profile_data = None

            async for event in lecturer_multi_agent_system.process_stream(
                message=chat_message.message,
                context=context,
                preferred_agent=chat_message.preferred_agent,
                model_preference=chat_message.model_preference or 'fast',
                db=db
            ):
                # Capture final answer and routing info
                if event.get("type") == "answer":
                    final_answer = event.get("content") or event.get("content_full") or ""
                elif event.get("type") == "routing":
                    agent_used = event.get("agent", "general")
                    agent_profile_data = event.get("profile")
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            # Save conversation history after streaming completes
            if final_answer:
                try:
                    conversation_service.append_message(
                        db, conversation_session, role="user",
                        content=chat_message.message, agent_type=agent_used,
                    )
                    assistant_msg = conversation_service.append_message(
                        db, conversation_session, role="assistant",
                        content=final_answer, agent_type=agent_used,
                        agent_name=agent_profile_data.get("display_name") if agent_profile_data else None,
                    )
                    await memory_service.maybe_extract_and_store(
                        db, user_id=user_id,
                        user_message=chat_message.message,
                        assistant_message=final_answer,
                        source_message_id=assistant_msg.id,
                    )
                    db.commit()
                except Exception as save_err:
                    logger.error(f"Error saving lecturer conversation: {save_err}")

        except Exception as e:
            logger.error(f"Error in lecturer streaming: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/ai-assistant/sessions")
async def get_chat_sessions(
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Lấy danh sách phiên chat của giảng viên"""
    from app.models.conversation import ConversationSession
    
    sessions = db.query(ConversationSession).filter(
        ConversationSession.user_id == current_user.id,
        ConversationSession.role == "lecturer_ai"
    ).order_by(ConversationSession.created_at.desc()).limit(50).all()
    
    return [{
        "id": s.id,
        "title": s.title or "AI Trợ giảng",
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "updated_at": s.created_at.isoformat() if s.created_at else None,  # Use created_at as fallback
        "message_count": len(s.messages) if s.messages else 0
    } for s in sessions]


@router.get("/ai-assistant/sessions/{session_id}/messages")
async def get_session_messages(
    session_id: int,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Lấy lịch sử tin nhắn của một phiên chat"""
    from app.models.conversation import ConversationSession, ConversationMessage
    
    session = db.query(ConversationSession).filter(
        ConversationSession.id == session_id,
        ConversationSession.user_id == current_user.id,
        ConversationSession.role == "lecturer_ai"
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên chat")
    
    messages = db.query(ConversationMessage).filter(
        ConversationMessage.conversation_id == session_id
    ).order_by(ConversationMessage.created_at.asc()).all()
    
    return [{
        "id": m.id,
        "role": m.role,
        "content": m.content,
        "agent_type": m.agent_type,
        "agent_name": m.agent_name,
        "created_at": m.created_at.isoformat() if m.created_at else None,
        "metadata": m.message_metadata
    } for m in messages]


@router.delete("/ai-assistant/sessions/{session_id}")
async def delete_chat_session(
    session_id: int,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db)
):
    """Xóa một phiên chat"""
    from app.models.conversation import ConversationSession
    
    session = db.query(ConversationSession).filter(
        ConversationSession.id == session_id,
        ConversationSession.user_id == current_user.id,
        ConversationSession.role == "lecturer_ai"
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên chat")
    
    db.delete(session)
    db.commit()
    
    return {"message": "Đã xóa phiên chat"}


# ─────────────────────────────────────────────────────────────────────────────
# ALERT / AUTO-ALERT FEATURES
# ─────────────────────────────────────────────────────────────────────────────
from pydantic import BaseModel as PydanticModel
class AlertStudentsRequest(PydanticModel):
    enrollment_ids: List[int]  # enrollment IDs of at-risk students
    section_id: int
    send_email: bool = True
    send_notification: bool = True
    custom_message: Optional[str] = None
    risk_context: Optional[dict] = None  # {"studentId": {"riskScore": N, "factors": [...]}}


class AlertSettingsRequest(PydanticModel):
    auto_alert_enabled: bool = False
    auto_alert_threshold: int = 50        # risk score threshold
    alert_send_email: bool = True
    alert_send_notification: bool = True
    reminder_grade_deadline: bool = True   # remind lecturer before grade deadline
    reminder_class_schedule: bool = True   # remind lecturer about upcoming classes
    auto_alert_frequency: str = "weekly"   # "daily" | "weekly"


# In-memory storage for lecturer alert settings (lecturer_id → settings dict)
_alert_settings: dict = {}


@router.post("/alert-students")
async def alert_students(
    payload: AlertStudentsRequest,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db),
):
    """
    Giảng viên gửi cảnh báo (email + thông báo trong app) cho sinh viên có nguy cơ.
    Nhận danh sách enrollment_ids, tra cứu student -> user để lấy email & user_id.
    """
    # Get section info for context
    section = db.query(CourseSection).filter(CourseSection.id == payload.section_id).first()
    section_label = f"{section.course.name} ({section.code})" if section and section.course else f"Lớp #{payload.section_id}"

    # Build lecturer name for email signature
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    lecturer_name = current_user.full_name or "Giảng viên"

    results = {"notified": 0, "emails_sent": 0, "failed": []}
    email_list = []
    notif_users = []

    for enrollment_id in payload.enrollment_ids:
        enrollment = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
        if not enrollment:
            results["failed"].append(enrollment_id)
            continue

        student = db.query(Student).filter(Student.id == enrollment.student_id).first()
        if not student:
            results["failed"].append(enrollment_id)
            continue

        student_user = db.query(User).filter(User.id == student.user_id).first()
        if not student_user:
            results["failed"].append(enrollment_id)
            continue

        # Get risk info for this student
        risk_ctx = (payload.risk_context or {}).get(str(enrollment_id), {})
        risk_score = risk_ctx.get("riskScore", 0)
        risk_factors = risk_ctx.get("factors", [])
        factors_text = "、".join(risk_factors) if risk_factors else "điểm học tập thấp"

        custom_msg = payload.custom_message or (
            f"Em đang có dấu hiệu học tập đáng lo ngại (điểm rủi ro: {risk_score}/100). "
            f"Nguyên nhân: {factors_text}."
        )

        # Create in-app notification
        if payload.send_notification:
            db.add(Notification(
                sender_id=current_user.id,
                recipient_id=student_user.id,
                title=f"⚠️ Cảnh báo học tập - {section_label}",
                content=(
                    f"Kính gửi {student_user.full_name},\n\n"
                    f"{custom_msg}\n\n"
                    f"Vui lòng liên hệ với giảng viên {lecturer_name} để được hỗ trợ kịp thời.\n\n"
                    f"Trân trọng,\n{lecturer_name}"
                ),
                notification_type="warning",
            ))
            notif_users.append(student_user.full_name)

        # Collect for email
        if payload.send_email and student_user.email:
            email_list.append({
                "email": student_user.email,
                "name": student_user.full_name,
                "custom_msg": custom_msg,
            })

        results["notified"] += 1

    db.commit()

    # Send emails (one per student to personalize)
    if email_list:
        for item in email_list:
            subject = f"Thông báo cảnh báo học tập - {section_label}"
            plain = (
                f"Kính gửi {item['name']},\n\n"
                f"{item['custom_msg']}\n\n"
                f"Hãy liên hệ với giảng viên {lecturer_name} để được hỗ trợ.\n\n"
                f"Trân trọng,\n{lecturer_name}\n{section_label}"
            )
            html = f"""
            <div style="font-family:sans-serif;max-width:600px;margin:auto">
              <div style="background:#dc2626;padding:20px;border-radius:8px 8px 0 0">
                <h2 style="color:white;margin:0">⚠️ Cảnh báo học tập</h2>
                <p style="color:#fecaca;margin:4px 0 0 0;font-size:13px">{section_label}</p>
              </div>
              <div style="padding:20px;border:1px solid #e5e7eb;border-top:none;border-radius:0 0 8px 8px">
                <p style="color:#374151">Kính gửi <strong>{item['name']}</strong>,</p>
                <p style="color:#374151;line-height:1.6">{item['custom_msg']}</p>
                <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:6px;padding:12px;margin:12px 0">
                  <p style="color:#991b1b;margin:0;font-size:13px">
                    📞 Vui lòng liên hệ với giảng viên <strong>{lecturer_name}</strong> để được hỗ trợ kịp thời.
                  </p>
                </div>
                <hr style="border:none;border-top:1px solid #e5e7eb;margin:20px 0"/>
                <p style="color:#9ca3af;font-size:12px;margin:0">EduConnect — Hệ thống quản lý đào tạo</p>
              </div>
            </div>
            """
            sent = await email_service.send_email_async([item["email"]], subject, plain, html)
            if sent:
                results["emails_sent"] += 1

    return {
        "message": f"Đã cảnh báo {results['notified']} sinh viên",
        "notified": results["notified"],
        "emails_sent": results["emails_sent"],
        "notifications_created": len(notif_users),
        "failed_count": len(results["failed"]),
    }


@router.get("/alert-settings")
async def get_alert_settings(current_user: User = Depends(get_lecturer_user)):
    """Lấy cài đặt tự động cảnh báo của giảng viên"""
    defaults = {
        "auto_alert_enabled": False,
        "auto_alert_threshold": 50,
        "alert_send_email": True,
        "alert_send_notification": True,
        "reminder_grade_deadline": True,
        "reminder_class_schedule": True,
        "auto_alert_frequency": "weekly",
    }
    return {**defaults, **_alert_settings.get(current_user.id, {})}


@router.put("/alert-settings")
async def update_alert_settings(
    payload: AlertSettingsRequest,
    current_user: User = Depends(get_lecturer_user),
):
    """Lưu cài đặt tự động cảnh báo"""
    _alert_settings[current_user.id] = payload.model_dump()
    return {"message": "Đã lưu cài đặt cảnh báo", **_alert_settings[current_user.id]}


# ─────────────────────────── Course Feedback (Lecturer) ─────────────────────────

@router.get("/feedback/{section_id}")
async def get_section_feedback(
    section_id: int,
    current_user: User = Depends(get_lecturer_user),
    db: Session = Depends(get_db),
):
    """Giảng viên xem đánh giá lớp học phần của mình (ẩn danh)"""
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy giảng viên")

    section = db.query(CourseSection).filter(
        CourseSection.id == section_id,
        CourseSection.lecturer_id == lecturer.id,
    ).first()
    if not section:
        raise HTTPException(status_code=403, detail="Lớp học phần không thuộc về bạn")

    feedbacks = (
        db.query(CourseFeedback)
        .filter(CourseFeedback.section_id == section_id)
        .order_by(CourseFeedback.created_at.desc())
        .all()
    )

    if not feedbacks:
        return {"section_code": section.code, "total": 0, "avg_rating": None, "feedbacks": []}

    avg_rating = sum(f.rating for f in feedbacks) / len(feedbacks)
    avg_content = None
    avg_teaching = None
    content_ratings = [f.content_rating for f in feedbacks if f.content_rating]
    teaching_ratings = [f.teaching_rating for f in feedbacks if f.teaching_rating]
    if content_ratings:
        avg_content = sum(content_ratings) / len(content_ratings)
    if teaching_ratings:
        avg_teaching = sum(teaching_ratings) / len(teaching_ratings)

    result_items = []
    for fb in feedbacks:
        item = {
            "id": fb.id,
            "rating": fb.rating,
            "content_rating": fb.content_rating,
            "teaching_rating": fb.teaching_rating,
            "comment": fb.comment,
            "created_at": fb.created_at.isoformat() if fb.created_at else None,
        }
        if not fb.is_anonymous:
            item["student_name"] = fb.student.user.full_name if fb.student and fb.student.user else None
        result_items.append(item)

    return {
        "section_code": section.code,
        "course_name": section.course.name if section.course else None,
        "total": len(feedbacks),
        "avg_rating": round(avg_rating, 2),
        "avg_content_rating": round(avg_content, 2) if avg_content else None,
        "avg_teaching_rating": round(avg_teaching, 2) if avg_teaching else None,
        "feedbacks": result_items,
    }

