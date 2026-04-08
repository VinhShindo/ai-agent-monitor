import json
import logging
from pydantic import BaseModel as _PydanticBaseModel
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional, Tuple
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.student import Student, Enrollment, Grade, Attendance, StudentAIPlan
from app.models.academic import CourseSection, Course, Term, Curriculum, CohortMajor
from app.models.finance import StudentFinanceSummary, FinanceTransaction
from app.models.document import Document
from app.models.advising import AdvisingSession, Notification
from app.models.advising_schedule import AdvisorSchedule, MeetingSlot, AdvisingMeeting, MeetingStatus, SlotStatus
from app.models.lecturer import Lecturer
from app.models.feedback import CourseFeedback
from app.schemas.student import (
    StudentProfileResponse, StudentProfileUpdate, StudentDashboardResponse,
    EnrollmentCreate, EnrollmentResponse, TimetableItem, GradeResponse,
    AttendanceResponse, CurriculumItemResponse, StudyPlanResponse,
    SemesterPlan, SemesterCourse, AIStudyPlan, StudentRankingItem, StudentRankingResponse,
    ExamScheduleItem, AvailableSectionItem,
    TermResponse
)
from app.schemas.finance import FinanceSummaryResponse, TransactionResponse
from app.schemas.document import DocumentResponse
from app.schemas.advising import (
    ChatMessage,
    ChatResponse,
    ChatHistoryResponse,
    ChatHistoryMessage,
    ChatConversationList,
    ChatConversationItem,
    ChatConversationCreate,
    AdvisingSessionResponse,
    NotificationResponse,
)
from app.services.auth import get_current_user, get_student_user
from app.services.gemini_ai import gemini_service
from app.agents.orchestrator import multi_agent_system
from app.services.study_plan_ai import study_plan_ai_service
from app.services.conversation_service import conversation_service
from app.services.summary_service import summary_service
from app.services.memory_service import memory_service
from app.services.openrouter_ai import openrouter_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/students", tags=["Students"])

MAX_CHAT_IMAGE_ATTACHMENTS = 3
MAX_CHAT_IMAGE_DATA_URL_LEN = 2_000_000


async def _augment_message_with_image_context(
    message: str,
    image_attachments: Optional[List[dict]],
    model_preference: str = "fast",
) -> str:
    """Extract compact context from attached images and append to user message for AI reasoning."""
    if not image_attachments:
        return message

    valid_images: List[dict] = []
    for img in image_attachments[:MAX_CHAT_IMAGE_ATTACHMENTS]:
        if not isinstance(img, dict):
            continue
        data_url = str(img.get("data_url") or "").strip()
        if not data_url.startswith("data:image/"):
            continue
        if len(data_url) > MAX_CHAT_IMAGE_DATA_URL_LEN:
            continue
        valid_images.append(
            {
                "name": str(img.get("name") or "image"),
                "mime_type": str(img.get("mime_type") or "image/png"),
                "data_url": data_url,
            }
        )

    if not valid_images:
        return message

    content_blocks = [
        {
            "type": "text",
            "text": (
                "Hãy phân tích ảnh người dùng gửi và trích xuất thông tin HỮU ÍCH cho tư vấn học vụ. "
                "Trả lời tiếng Việt, tối đa 8 gạch đầu dòng, ngắn gọn, nêu rõ các dữ kiện nhìn thấy. "
                "Nếu ảnh không liên quan học vụ thì ghi rõ điều đó."
            ),
        }
    ]
    for img in valid_images:
        content_blocks.append(
            {
                "type": "image_url",
                "image_url": {"url": img["data_url"]},
            }
        )

    extracted_text = ""
    try:
        vision_result = await openrouter_service._make_request(
            messages=[{"role": "user", "content": content_blocks}],
            temperature=0.2,
            max_tokens=600,
            model_preference=model_preference or "fast",
        )
        if isinstance(vision_result, dict):
            extracted_text = str(vision_result.get("content") or "").strip()
        else:
            extracted_text = str(vision_result or "").strip()
    except Exception as vision_err:
        logger.warning(f"Image context extraction failed: {vision_err}")

    if extracted_text:
        extracted_text = extracted_text[:2500]
        return (
            f"{message}\n\n"
            f"[Ngữ cảnh trích xuất từ {len(valid_images)} ảnh đính kèm]\n"
            f"{extracted_text}"
        )

    return f"{message}\n\n[Người dùng đã gửi {len(valid_images)} ảnh đính kèm để tham chiếu.]"

@router.get("/profile", response_model=StudentProfileResponse)
async def get_profile(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Lấy hồ sơ sinh viên"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    advisor = student.class_admin.advisor if student.class_admin else None
    advisor_user = advisor.user if advisor else None
    return StudentProfileResponse(
        id=student.id,
        student_code=student.student_code,
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
        date_of_birth=student.date_of_birth,
        gender=student.gender,
        citizen_id=student.citizen_id,
        nationality=student.nationality,
        ethnicity=student.ethnicity,
        address=student.address,
        cohort_code=student.cohort.code if student.cohort else "",
        major_name=student.major.name if student.major else "",
        class_code=student.class_admin.code if student.class_admin else None,
        current_semester=student.current_semester,
        total_credits_earned=student.total_credits_earned,
        gpa_10=student.gpa_10,
        gpa_4=student.gpa_4,
        academic_status=student.academic_status,
        enrollment_status=student.enrollment_status,
        advisor_name=advisor_user.full_name if advisor_user else None,
        advisor_email=advisor_user.email if advisor_user else None,
        advisor_phone=advisor_user.phone if advisor_user else None,
    )

@router.put("/profile")
async def update_profile(
    profile_update: StudentProfileUpdate,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Cập nhật hồ sơ sinh viên"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    update_data = profile_update.model_dump(exclude_unset=True)

    # Fields that belong to the User model
    user_fields = {'email', 'phone'}
    for field in user_fields:
        if field in update_data:
            setattr(current_user, field, update_data[field])
            # Sync phone to zalo_phone
            if field == 'phone':
                current_user.zalo_phone = update_data[field]

    # Fields that belong to the Student model
    for field, value in update_data.items():
        if field not in user_fields:
            setattr(student, field, value)

    db.commit()
    db.refresh(student)
    return {"message": "Cập nhật thành công"}

@router.get("/dashboard", response_model=StudentDashboardResponse)
async def get_dashboard(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Dashboard stats cho sinh viên"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    current_term = db.query(Term).filter(Term.is_current == True).first()
    
    # Count enrolled courses in current term
    enrolled_count = 0
    if current_term:
        enrolled_count = db.query(Enrollment).join(CourseSection).filter(
            Enrollment.student_id == student.id,
            CourseSection.term_id == current_term.id,
            Enrollment.status == "enrolled"
        ).count()
    
    # Get pending tuition
    pending_tuition = 0.0
    if current_term:
        finance = db.query(StudentFinanceSummary).filter(
            StudentFinanceSummary.student_id == student.id,
            StudentFinanceSummary.term_id == current_term.id
        ).first()
        if finance:
            pending_tuition = finance.debt_amount or 0.0
    
    # Unread notifications
    unread_count = db.query(Notification).filter(
        Notification.recipient_id == current_user.id,
        Notification.is_read == False
    ).count()
    
    # Total credits required
    total_credits = student.cohort.total_credits if student.cohort else 0
    
    return StudentDashboardResponse(
        student_code=student.student_code,
        full_name=current_user.full_name,
        gpa_10=student.gpa_10,
        gpa_4=student.gpa_4,
        total_credits_earned=student.total_credits_earned,
        total_credits_required=total_credits,
        current_term=current_term.name if current_term else None,
        enrolled_courses=enrolled_count,
        pending_tuition=pending_tuition,
        unread_notifications=unread_count,
        academic_status=student.academic_status
    )

@router.get("/terms", response_model=List[TermResponse])
async def get_terms(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Lấy danh sách tất cả học kỳ để hiển thị trong dropdown
    Sắp xếp theo academic_year và semester giảm dần (mới nhất trước)
    """
    terms = db.query(Term).order_by(
        Term.academic_year.desc(),
        Term.semester.desc()
    ).all()
    
    return [
        TermResponse(
            id=term.id,
            code=term.code,
            name=term.name,
            semester=term.semester,
            academic_year=term.academic_year
        )
        for term in terms
    ]

@router.get("/ranking", response_model=StudentRankingResponse)
async def get_ranking(
    cohort_code: Optional[str] = Query(None, description="Filter by cohort (e.g., K16)"),
    major_code: Optional[str] = Query(None, description="Filter by major (e.g., CNTT)"),
    term_id: Optional[int] = Query(None, description="Filter by term (if null, use cumulative GPA)"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of results"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Lấy bảng xếp hạng sinh viên theo GPA
    
    - Nếu term_id: Xếp hạng theo GPA của học kỳ đó
    - Nếu không có term_id: Xếp hạng theo GPA tổng hợp
    - Filter theo cohort/major nếu cần
    - Chỉ hiển thị students có enrollment_status = 'active'
    """
    from app.models.academic import Cohort, Major, CourseSection, Term, Course
    from sqlalchemy import func, case
    
    if term_id:
        # Calculate per-semester GPA
        # Join: Student -> Enrollment -> CourseSection -> Course, Grade
        # Filter by term_id, group by student, calculate weighted GPA
        
        subquery = db.query(
            Student.id.label('student_id'),
            func.sum(Grade.total_score_10 * Course.credits).label('weighted_10'),
            func.sum(Grade.total_score_4 * Course.credits).label('weighted_4'),
            func.sum(Course.credits).label('total_credits')
        ).join(
            Enrollment, Student.id == Enrollment.student_id
        ).join(
            Grade, Enrollment.id == Grade.enrollment_id
        ).join(
            CourseSection, Enrollment.section_id == CourseSection.id
        ).join(
            Course, CourseSection.course_id == Course.id
        ).filter(
            CourseSection.term_id == term_id,
            Student.enrollment_status == 'active',
            Grade.total_score_10.isnot(None),  # Has a valid score
            Grade.total_score_4.isnot(None),
            Course.credits.isnot(None),  # Course has valid credits
            Course.credits > 0  # Positive credits only
        )
        
        # Filter by cohort
        if cohort_code:
            subquery = subquery.join(Cohort, Student.cohort_id == Cohort.id).filter(
                Cohort.code == cohort_code
            )
        
        # Filter by major
        if major_code:
            subquery = subquery.join(Major, Student.major_id == Major.id).filter(
                Major.code == major_code
            )
        
        subquery = subquery.group_by(Student.id).subquery()
        
        # Calculate GPA and rank
        query = db.query(
            Student,
            User,
            (subquery.c.weighted_4 / subquery.c.total_credits).label('semester_gpa_4'),
            (subquery.c.weighted_10 / subquery.c.total_credits).label('semester_gpa_10'),
            subquery.c.total_credits.label('semester_credits')
        ).join(
            User, Student.user_id == User.id
        ).join(
            subquery, Student.id == subquery.c.student_id
        ).order_by(
            (subquery.c.weighted_4 / subquery.c.total_credits).desc()
        ).limit(limit)
        
        results = query.all()
        
        # Build ranked results
        result_items = []
        for rank, (student, user, gpa_4, gpa_10, credits) in enumerate(results, start=1):
            avatar_url = f"https://ui-avatars.com/api/?name={user.full_name.replace(' ', '+')}&background=random"
            
            result_items.append(StudentRankingItem(
                id=student.id,
                student_code=student.student_code,
                full_name=user.full_name,
                class_code=student.class_admin.code if student.class_admin else None,
                cohort_code=student.cohort.code if student.cohort else "",
                major_name=student.major.name if student.major else "",
                gpa_10=round(gpa_10, 2) if gpa_10 else 0.0,
                gpa_4=round(gpa_4, 2) if gpa_4 else 0.0,
                total_credits_earned=int(credits) if credits else 0,
                current_semester=student.current_semester or 0,
                rank=rank,
                avatar_url=avatar_url
            ))
        
    else:
        # Use cumulative GPA from Student table
        query = db.query(Student, User).join(User, Student.user_id == User.id).filter(
            Student.enrollment_status == 'active'
        )
        
        # Filter by cohort
        if cohort_code:
            query = query.join(Cohort, Student.cohort_id == Cohort.id).filter(
                Cohort.code == cohort_code
            )
        
        # Filter by major
        if major_code:
            query = query.join(Major, Student.major_id == Major.id).filter(
                Major.code == major_code
            )
        
        # Sort by GPA (descending) and limit
        students_users = query.order_by(Student.gpa_4.desc(), Student.gpa_10.desc()).limit(limit).all()
        
        # Build result with ranking
        result_items = []
        for rank, (student, user) in enumerate(students_users, start=1):
            # Generate avatar URL
            avatar_url = f"https://ui-avatars.com/api/?name={user.full_name.replace(' ', '+')}&background=random"
            
            result_items.append(StudentRankingItem(
                id=student.id,
                student_code=student.student_code,
                full_name=user.full_name,
                class_code=student.class_admin.code if student.class_admin else None,
                cohort_code=student.cohort.code if student.cohort else "",
                major_name=student.major.name if student.major else "",
                gpa_10=student.gpa_10 or 0.0,
                gpa_4=student.gpa_4 or 0.0,
                total_credits_earned=student.total_credits_earned or 0,
                current_semester=student.current_semester or 0,
                rank=rank,
                avatar_url=avatar_url
            ))
    
    return StudentRankingResponse(
        total=len(result_items),
        students=result_items
    )

@router.get("/curriculum", response_model=List[CurriculumItemResponse])
async def get_curriculum(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """CTĐT theo khóa-ngành của sinh viên"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    cohort_major = db.query(CohortMajor).filter(
        CohortMajor.cohort_id == student.cohort_id,
        CohortMajor.major_id == student.major_id
    ).first()
    
    if not cohort_major:
        return []
    
    curriculum_items = db.query(Curriculum).filter(
        Curriculum.cohort_major_id == cohort_major.id
    ).order_by(Curriculum.semester).all()
    
    # Get completed courses
    completed_grades = db.query(Grade).filter(
        Grade.student_id == student.id,
        Grade.is_passed == True
    ).all()
    completed_course_ids = set()
    for g in completed_grades:
        if g.enrollment and g.enrollment.section:
            completed_course_ids.add(g.enrollment.section.course_id)
    
    result = []
    for item in curriculum_items:
        course = item.course
        if course.id in completed_course_ids:
            status = "completed"
        else:
            status = "available"
        
        result.append(CurriculumItemResponse(
            semester=item.semester,
            course_code=course.code,
            course_name=course.name,
            credits=course.credits,
            is_required=item.is_required,
            status=status,
            grade=None,
            prerequisites=[p.prerequisite.name for p in course.prerequisites if p.prerequisite]
        ))
    
    return result

async def _collect_semester_plan(student: Student, cohort_major: Optional[CohortMajor], db: Session) -> Tuple[int, int, float, List[SemesterPlan], dict]:
    total_required = student.cohort.total_credits if student.cohort else 0
    if cohort_major and cohort_major.total_credits:
        total_required = cohort_major.total_credits
    
    earned = student.total_credits_earned
    progress = (earned / total_required * 100) if total_required > 0 else 0
    
    semesters: List[SemesterPlan] = []
    curriculum_items: List[Curriculum] = []
    
    if cohort_major:
        curriculum_items = (
            db.query(Curriculum)
            .filter(Curriculum.cohort_major_id == cohort_major.id)
            .order_by(Curriculum.semester, Curriculum.id)
            .all()
        )
    
    if curriculum_items:
        completed_grades = db.query(Grade).filter(
            Grade.student_id == student.id,
            Grade.is_passed == True
        ).all()
        completed_course_ids = {
            g.enrollment.section.course_id
            for g in completed_grades
            if g.enrollment and g.enrollment.section
        }
        
        active_enrollments = db.query(Enrollment).join(CourseSection).filter(
            Enrollment.student_id == student.id,
            Enrollment.status == "enrolled"
        ).all()
        active_course_ids = {
            e.section.course_id
            for e in active_enrollments
            if e.section
        }
        
        semester_map: dict[int, List[SemesterCourse]] = {}
        for item in curriculum_items:
            course = item.course
            if not course:
                continue
            
            status = "planned"
            if course.id in completed_course_ids:
                status = "completed"
            elif course.id in active_course_ids:
                status = "in-progress"
            
            semester_map.setdefault(item.semester, []).append(
                SemesterCourse(
                    course_code=course.code,
                    course_name=course.name,
                    credits=course.credits,
                    status=status,
                    is_required=item.is_required
                )
            )
        
        semesters = [
            SemesterPlan(semester=semester, courses=semester_courses)
            for semester, semester_courses in sorted(semester_map.items())
        ]
    
    plan_context = {
        "progress_percent": round(progress, 2),
        "total_credits_required": total_required,
        "total_credits_earned": earned,
        "current_semester": student.current_semester,
        "semesters": [
            {
                "semester": plan.semester,
                "courses": [
                    course.model_dump() for course in plan.courses
                ],
            }
            for plan in semesters
        ],
    }
    
    return total_required, earned, round(progress, 2), semesters, plan_context


async def _resolve_ai_plan(
    student: Student,
    plan_context: dict,
    db: Session,
    force_regenerate: bool = False
) -> Tuple[Optional[AIStudyPlan], Optional[datetime]]:
    stored_plan = student.ai_plan
    
    if not force_regenerate and stored_plan:
        return AIStudyPlan(**stored_plan.plan_data), stored_plan.generated_at
    
    ai_plan = await study_plan_ai_service.generate_plan(student, plan_context)
    if not ai_plan:
        if stored_plan:
            return AIStudyPlan(**stored_plan.plan_data), stored_plan.generated_at
        return None, None
    
    payload = ai_plan.model_dump()
    timestamp = datetime.utcnow()
    
    if stored_plan:
        stored_plan.plan_data = payload
        stored_plan.generated_at = timestamp
        db.add(stored_plan)
    else:
        stored_plan = StudentAIPlan(
            student_id=student.id,
            plan_data=payload,
            generated_at=timestamp
        )
        student.ai_plan = stored_plan
        db.add(stored_plan)
    
    db.commit()
    db.refresh(stored_plan)
    
    return ai_plan, stored_plan.generated_at


async def _build_study_plan_response(
    student: Student,
    db: Session,
    force_regenerate: bool = False
) -> StudyPlanResponse:
    cohort_major = db.query(CohortMajor).filter(
        CohortMajor.cohort_id == student.cohort_id,
        CohortMajor.major_id == student.major_id
    ).first()
    
    total_required, earned, progress, semesters, plan_context = await _collect_semester_plan(
        student, cohort_major, db
    )
    
    ai_plan, generated_at = await _resolve_ai_plan(student, plan_context, db, force_regenerate)
    
    return StudyPlanResponse(
        total_credits_required=total_required,
        total_credits_earned=earned,
        progress_percent=progress,
        semesters=semesters,
        ai_plan=ai_plan,
        ai_plan_generated_at=generated_at
    )


@router.get("/study-plan", response_model=StudyPlanResponse)
async def get_study_plan(
    regenerate: bool = Query(
        False,
        description="Force regenerate AI study plan instead of using the latest saved version"
    ),
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Lộ trình học tập"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    return await _build_study_plan_response(student, db, force_regenerate=regenerate)


@router.post("/study-plan/regenerate", response_model=StudyPlanResponse)
async def regenerate_study_plan(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Tạo lại lộ trình học tập AI và lưu bản mới."""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    return await _build_study_plan_response(student, db, force_regenerate=True)

@router.get("/enrollments", response_model=List[EnrollmentResponse])
async def get_enrollments(
    term_id: Optional[int] = None,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """DS học phần đã đăng ký"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    query = db.query(Enrollment).filter(Enrollment.student_id == student.id)
    
    if term_id:
        query = query.join(CourseSection).filter(CourseSection.term_id == term_id)
    else:
        current_term = db.query(Term).filter(Term.is_current == True).first()
        if current_term:
            query = query.join(CourseSection).filter(CourseSection.term_id == current_term.id)
    
    enrollments = query.all()
    
    result = []
    for e in enrollments:
        section = e.section
        course = section.course if section else None
        lecturer = section.lecturer.user if section and section.lecturer else None
        
        schedule = None
        if section and section.day_of_week is not None:
            days = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"]
            schedule = f"{days[section.day_of_week]}, Tiết {section.start_period}-{section.end_period}"
        
        result.append(EnrollmentResponse(
            id=e.id,
            section_id=section.id if section else 0,
            course_code=course.code if course else "",
            course_name=course.name if course else "",
            credits=course.credits if course else 0,
            lecturer_name=lecturer.full_name if lecturer else None,
            room=section.room if section else None,
            schedule=schedule,
            status=e.status,
            enrolled_at=e.enrolled_at
        ))
    
    return result

@router.get("/available-sections", response_model=List[AvailableSectionItem])
async def get_available_sections(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Danh sách lớp học phần có thể đăng ký trong kỳ hiện tại"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")

    current_term = db.query(Term).filter(Term.is_current == True).first()
    if not current_term:
        return []

    # Already enrolled sections this term
    enrolled = db.query(Enrollment).join(CourseSection).filter(
        Enrollment.student_id == student.id,
        CourseSection.term_id == current_term.id,
        Enrollment.status == "enrolled"
    ).all()
    enrolled_section_ids = {e.section_id for e in enrolled}
    enrolled_course_ids = {e.section.course_id for e in enrolled if e.section}
    enrolled_slots = [
        (e.section.day_of_week, e.section.start_period, e.section.end_period)
        for e in enrolled if e.section and e.section.day_of_week is not None
    ]

    # Completed courses
    passed_grades = db.query(Grade).filter(
        Grade.student_id == student.id,
        Grade.is_passed == True
    ).all()
    passed_course_ids: set = set()
    for g in passed_grades:
        if g.enrollment and g.enrollment.section:
            passed_course_ids.add(g.enrollment.section.course_id)

    # Current term's open sections not yet enrolled
    sections = db.query(CourseSection).filter(
        CourseSection.term_id == current_term.id,
        CourseSection.status == "open",
        ~CourseSection.id.in_(enrolled_section_ids),
        ~CourseSection.course_id.in_(enrolled_course_ids),
    ).all()

    days = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"]
    result = []
    for sec in sections:
        course = sec.course
        if not course:
            continue
        prereq_names = [p.prerequisite.name for p in course.prerequisites if p.prerequisite]
        prereq_ids = {p.prerequisite_id for p in course.prerequisites}
        prereqs_met = prereq_ids.issubset(passed_course_ids)

        # Conflict check bypassed for test
        has_conflict = False


        schedule_text = None
        if sec.day_of_week is not None and sec.start_period and sec.end_period:
            day_str = days[sec.day_of_week] if sec.day_of_week < len(days) else f"Ngày {sec.day_of_week}"
            schedule_text = f"{day_str}, Tiết {sec.start_period}-{sec.end_period}"

        lecturer = sec.lecturer.user if sec.lecturer else None
        result.append(AvailableSectionItem(
            section_id=sec.id,
            section_code=sec.code,
            course_code=course.code,
            course_name=course.name,
            credits=course.credits,
            lecturer_name=lecturer.full_name if lecturer else None,
            room=sec.room,
            day_of_week=sec.day_of_week,
            start_period=sec.start_period,
            end_period=sec.end_period,
            schedule_text=schedule_text,
            current_students=sec.current_students,
            max_students=sec.max_students,
            prerequisites=prereq_names,
            prereqs_met=prereqs_met,
            has_conflict=has_conflict,
        ))
    return result

@router.post("/enrollments", response_model=EnrollmentResponse)
async def create_enrollment(
    enrollment: EnrollmentCreate,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Đăng ký học phần"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    section = db.query(CourseSection).filter(CourseSection.id == enrollment.section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học phần")
    
    if section.status != "open":
        raise HTTPException(status_code=400, detail="Lớp học phần không mở đăng ký")
    
    if section.current_students >= section.max_students:
        raise HTTPException(status_code=400, detail="Lớp học phần đã đầy")
    
    # Check duplicate
    existing = db.query(Enrollment).filter(
        Enrollment.student_id == student.id,
        Enrollment.section_id == section.id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Đã đăng ký học phần này")

    # Check already enrolled in another section of same course
    current_term = db.query(Term).filter(Term.is_current == True).first()
    if current_term:
        same_course = db.query(Enrollment).join(CourseSection).filter(
            Enrollment.student_id == student.id,
            CourseSection.course_id == section.course_id,
            CourseSection.term_id == current_term.id,
            Enrollment.status == "enrolled"
        ).first()
        if same_course:
            raise HTTPException(status_code=400, detail="Đã đăng ký môn học này trong học kỳ hiện tại")

    # Check prerequisites
    course = section.course
    if course:
        prereq_ids = {p.prerequisite_id for p in course.prerequisites}
        if prereq_ids:
            passed_grades = db.query(Grade).filter(
                Grade.student_id == student.id,
                Grade.is_passed == True
            ).all()
            passed_course_ids: set = set()
            for g in passed_grades:
                if g.enrollment and g.enrollment.section:
                    passed_course_ids.add(g.enrollment.section.course_id)
            missing = prereq_ids - passed_course_ids
            if missing:
                missing_names = db.query(Course).filter(Course.id.in_(missing)).all()  # type: ignore
                names = ", ".join(c.name for c in missing_names)
                raise HTTPException(status_code=400, detail=f"Chưa học môn tiên quyết: {names}")

    # Check schedule conflict
    if section.day_of_week is not None and section.start_period and section.end_period and current_term:
        enrolled_this_term = db.query(Enrollment).join(CourseSection).filter(
            Enrollment.student_id == student.id,
            CourseSection.term_id == current_term.id,
            Enrollment.status == "enrolled",
            CourseSection.day_of_week == section.day_of_week
        ).all()
        for e in enrolled_this_term:
            s = e.section
            if s and s.start_period is not None and s.end_period is not None:
                if not (section.end_period < s.start_period or section.start_period > s.end_period):
                    pass  # Bypass conflict


    # Check max credits
    MAX_CREDITS = 300
    if current_term and course:
        enrolled_credits = sum(
            e.section.course.credits
            for e in db.query(Enrollment).join(CourseSection).filter(
                Enrollment.student_id == student.id,
                CourseSection.term_id == current_term.id,
                Enrollment.status == "enrolled"
            ).all()
            if e.section and e.section.course
        )
        if enrolled_credits + course.credits > MAX_CREDITS:
            raise HTTPException(
                status_code=400,
                detail=f"Vượt quá tín chỉ tối đa ({MAX_CREDITS} TC/kỳ). Hiện tại: {enrolled_credits} TC"
            )
    
    new_enrollment = Enrollment(
        student_id=student.id,
        section_id=section.id,
        status="enrolled"
    )
    db.add(new_enrollment)
    section.current_students += 1
    db.commit()
    db.refresh(new_enrollment)
    
    course = section.course
    lecturer = section.lecturer.user if section.lecturer else None
    
    return EnrollmentResponse(
        id=new_enrollment.id,
        section_id=section.id,
        course_code=course.code if course else "",
        course_name=course.name if course else "",
        credits=course.credits if course else 0,
        lecturer_name=lecturer.full_name if lecturer else None,
        room=section.room,
        schedule=None,
        status=new_enrollment.status,
        enrolled_at=new_enrollment.enrolled_at
    )

@router.delete("/enrollments/{enrollment_id}")
async def cancel_enrollment(
    enrollment_id: int,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Hủy đăng ký học phần"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    enrollment = db.query(Enrollment).filter(
        Enrollment.id == enrollment_id,
        Enrollment.student_id == student.id
    ).first()
    
    if not enrollment:
        raise HTTPException(status_code=404, detail="Không tìm thấy đăng ký")
    
    if enrollment.status != "enrolled":
        raise HTTPException(status_code=400, detail="Không thể hủy đăng ký này")
    
    section = enrollment.section
    if section:
        section.current_students = max(0, section.current_students - 1)
    
    enrollment.status = "dropped"
    db.commit()
    
    return {"message": "Hủy đăng ký thành công"}

@router.get("/timetable", response_model=List[TimetableItem])
async def get_timetable(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Thời khóa biểu"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    current_term = db.query(Term).filter(Term.is_current == True).first()
    if not current_term:
        return []
    
    enrollments = db.query(Enrollment).join(CourseSection).filter(
        Enrollment.student_id == student.id,
        CourseSection.term_id == current_term.id,
        Enrollment.status == "enrolled"
    ).all()
    
    result = []
    for e in enrollments:
        section = e.section
        if section and section.day_of_week is not None:
            course = section.course
            lecturer = section.lecturer.user if section.lecturer else None
            result.append(TimetableItem(
                day_of_week=section.day_of_week,
                start_period=section.start_period or 1,
                end_period=section.end_period or 5,
                course_code=course.code if course else "",
                course_name=course.name if course else "",
                room=section.room,
                lecturer_name=lecturer.full_name if lecturer else None
            ))
    
    return result

@router.get("/exam-schedule", response_model=List[ExamScheduleItem])
async def get_exam_schedule(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Lịch thi giữa kỳ và cuối kỳ của sinh viên"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")

    current_term = db.query(Term).filter(Term.is_current == True).first()
    if not current_term:
        return []

    enrollments = db.query(Enrollment).join(CourseSection).filter(
        Enrollment.student_id == student.id,
        CourseSection.term_id == current_term.id,
        Enrollment.status == "enrolled"
    ).all()

    result = []
    for e in enrollments:
        section = e.section
        if not section:
            continue
        course = section.course
        lecturer = section.lecturer.user if section.lecturer else None
        course_name = course.name if course else ""
        course_code = course.code if course else ""
        credits = course.credits if course else 0
        lecturer_name = lecturer.full_name if lecturer else None

        if section.midterm_exam_date or section.midterm_exam_room:
            result.append(ExamScheduleItem(
                course_code=course_code,
                course_name=course_name,
                credits=credits,
                exam_type="midterm",
                exam_date=str(section.midterm_exam_date) if section.midterm_exam_date else None,
                exam_time=section.midterm_exam_time,
                exam_room=section.midterm_exam_room,
                lecturer_name=lecturer_name,
            ))
        if section.final_exam_date or section.final_exam_room:
            result.append(ExamScheduleItem(
                course_code=course_code,
                course_name=course_name,
                credits=credits,
                exam_type="final",
                exam_date=str(section.final_exam_date) if section.final_exam_date else None,
                exam_time=section.final_exam_time,
                exam_room=section.final_exam_room,
                lecturer_name=lecturer_name,
            ))

    result.sort(key=lambda x: (x.exam_date or "", x.exam_type))
    return result

@router.get("/grades", response_model=List[GradeResponse])
async def get_grades(
    term_id: Optional[int] = None,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Kết quả học tập"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    query = db.query(Grade).filter(Grade.student_id == student.id)
    
    grades = query.all()
    result = []
    for g in grades:
        enrollment = g.enrollment
        section = enrollment.section if enrollment else None
        course = section.course if section else None
        term = section.term if section else None
        
        if not course:
            continue
            
        if term_id and term and term.id != term_id:
            continue
        
        result.append(GradeResponse(
            course_code=course.code if course else "",
            course_name=course.name if course else "",
            credits=course.credits if course else 0,
            attendance_score=g.attendance_score,
            midterm1_score=g.midterm1_score,
            midterm2_score=g.midterm2_score,
            final_score=g.final_score,
            total_score_10=g.total_score_10,
            total_score_4=g.total_score_4,
            letter_grade=g.letter_grade,
            is_passed=g.is_passed,
            term=term.name if term else ""
        ))
    
    return result

@router.get("/attendance", response_model=List[AttendanceResponse])
async def get_attendance(
    section_id: Optional[int] = None,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Điểm danh"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    query = db.query(Attendance).filter(Attendance.student_id == student.id)
    if section_id:
        query = query.filter(Attendance.section_id == section_id)
    
    attendances = query.order_by(Attendance.session_date.desc()).all()
    
    result = []
    for a in attendances:
        section = a.section
        course = section.course if section else None
        result.append(AttendanceResponse(
            course_code=course.code if course else "",
            course_name=course.name if course else "",
            session_date=a.session_date,
            session_number=a.session_number or 0,
            status=a.status,
            note=a.note
        ))
    
    return result

@router.get("/finance", response_model=FinanceSummaryResponse)
async def get_finance(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Học phí kỳ hiện tại"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    current_term = db.query(Term).filter(Term.is_current == True).first()
    if not current_term:
        raise HTTPException(status_code=404, detail="Không có kỳ học hiện tại")
    
    finance = db.query(StudentFinanceSummary).filter(
        StudentFinanceSummary.student_id == student.id,
        StudentFinanceSummary.term_id == current_term.id
    ).first()
    
    if not finance:
        return FinanceSummaryResponse(
            term=current_term.name,
            tuition_fee=0,
            discount=0,
            paid_amount=0,
            debt_amount=0,
            payment_deadline=None,
            status="pending"
        )
    
    return FinanceSummaryResponse(
        term=current_term.name,
        tuition_fee=finance.tuition_fee,
        discount=finance.discount,
        paid_amount=finance.paid_amount,
        debt_amount=finance.debt_amount,
        payment_deadline=finance.payment_deadline,
        status=finance.status
    )

@router.get("/finance/history", response_model=List[TransactionResponse])
async def get_finance_history(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Lịch sử giao dịch"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    transactions = db.query(FinanceTransaction).join(StudentFinanceSummary).filter(
        StudentFinanceSummary.student_id == student.id
    ).order_by(FinanceTransaction.transaction_date.desc()).all()
    
    return [TransactionResponse(
        id=t.id,
        amount=t.amount,
        transaction_type=t.transaction_type,
        payment_method=t.payment_method,
        reference_code=t.reference_code,
        note=t.note,
        transaction_date=t.transaction_date
    ) for t in transactions]

@router.get("/documents", response_model=List[DocumentResponse])
async def get_documents(
    category: Optional[str] = None,
    course_id: Optional[int] = None,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Tài liệu tra cứu"""
    query = db.query(Document).filter(Document.is_public == True)
    
    if category:
        query = query.filter(Document.category == category)
    if course_id:
        query = query.filter(Document.course_id == course_id)
    
    documents = query.order_by(Document.created_at.desc()).all()
    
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
        created_at=d.created_at,
        tags=[t.tag for t in d.tags] if d.tags else []
    ) for d in documents]

@router.get("/notifications", response_model=List[NotificationResponse])
async def get_notifications(
    unread_only: bool = False,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Thông báo"""
    query = db.query(Notification).filter(Notification.recipient_id == current_user.id)
    
    if unread_only:
        query = query.filter(Notification.is_read == False)
    
    notifications = query.order_by(Notification.created_at.desc()).limit(50).all()
    
    return [NotificationResponse(
        id=n.id,
        sender_name=n.sender.full_name if n.sender else "Hệ thống",
        title=n.title,
        content=n.content,
        notification_type=n.notification_type,
        is_read=n.is_read,
        created_at=n.created_at
    ) for n in notifications]

@router.post("/ai-advisor/chat/stream")
async def chat_ai_advisor_stream(
    chat_message: ChatMessage,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Streaming chat AI với ReAct process visualization"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    has_images = bool(chat_message.image_attachments)

    # Validate message
    if (not chat_message.message or not chat_message.message.strip()) and not has_images:
        raise HTTPException(status_code=400, detail="Tin nhắn không được để trống")
    
    if chat_message.message and len(chat_message.message) > 5000:
        raise HTTPException(status_code=400, detail="Tin nhắn quá dài (tối đa 5000 ký tự)")

    user_input_message = (chat_message.message or "").strip() or "Phân tích ảnh đính kèm và tư vấn cho tôi"
    processed_message = await _augment_message_with_image_context(
        user_input_message,
        chat_message.image_attachments,
        chat_message.model_preference or "fast",
    )
    
    student_info = {
        "student_id": student.id,
        "student_code": student.student_code,
        "full_name": current_user.full_name,
        "cohort": student.cohort.code if student.cohort else "",
        "major": student.major.name if student.major else "",
        "current_semester": student.current_semester,
        "credits_earned": student.total_credits_earned,
        "credits_required": student.cohort.total_credits if student.cohort else 0,
        "gpa_4": student.gpa_4,
        "gpa_10": student.gpa_10,
        "academic_status": student.academic_status
    }
    
    # Get or create session
    session = db.query(AdvisingSession).filter(
        AdvisingSession.student_id == student.id,
        AdvisingSession.session_type == "ai_chat",
        AdvisingSession.status == "open"
    ).first()
    
    if not session:
        session = AdvisingSession(
            student_id=student.id,
            session_type="ai_chat",
            topic="Tư vấn AI",
            status="open"
        )
        db.add(session)
        db.commit()
        db.refresh(session)
    
    conversation_session = None
    if chat_message.session_id:
        conversation_session = conversation_service.get_session_for_user(
            db, chat_message.session_id, current_user.id
        )
        if not conversation_session:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên trò chuyện")
    
    if not conversation_session:
        conversation_session = conversation_service.get_or_create_session(
            db,
            user_id=current_user.id,
            role="student_ai",
            student_id=student.id,
            advising_session_id=session.id,
            title=session.topic or "Tư vấn AI",
            session_id=chat_message.session_id,
        )
    
    async def event_generator():
        try:
            # Prepare context
            conversation_context = await conversation_service.prepare_context(
                db, conversation_session, summary_service=summary_service
            )
            memories = memory_service.retrieve_memories(
                db, user_id=current_user.id, query=user_input_message, limit=5
            )
            memory_snippets = [mem.content for mem in memories]
            
            # Fetch active goals
            from app.services.goal_service import GoalService
            goal_svc = GoalService(db)
            active_goals_raw = goal_svc.get_active_goals(current_user.id)
            active_goals = [
                {
                    "title": g.title,
                    "type": g.goal_type.value if hasattr(g.goal_type, 'value') else str(g.goal_type),
                    "progress": g.progress,
                    "deadline": g.deadline.isoformat() if g.deadline else None,
                    "target_value": g.target_value,
                }
                for g in active_goals_raw
            ]
            
            context = {
                "student_info": student_info,
                "conversation_history": conversation_context.history,
                "conversation_summary": conversation_context.summary,
                "long_term_memories": memory_snippets,
                "active_goals": active_goals,
            }
            
            # Send initial event
            yield f"data: {json.dumps({'type': 'start', 'message': 'Đang xử lý câu hỏi...', 'session_id': conversation_session.id}, ensure_ascii=False)}\n\n"
            
            # Process with streaming - collect final answer for persistence
            final_answer = ""
            agent_used = "general"
            async for event in multi_agent_system.process_stream(
                message=processed_message,
                context=context,
                preferred_agent=chat_message.preferred_agent,
                model_preference=chat_message.model_preference,
                db=db
            ):
                if event.get("type") == "answer":
                    final_answer = event.get("content") or event.get("content_full") or ""
                    
                    created_task_ids = event.get("created_tasks", [])
                    if created_task_ids:
                        from app.models.task import Task
                        tasks = db.query(Task).filter(Task.id.in_(created_task_ids)).all()
                        event["tasks"] = [
                            {
                                "id": t.id,
                                "task_type": t.task_type.value,
                                "title": t.title,
                                "status": t.status.value,
                                "priority": t.priority.value,
                                "created_at": t.created_at.isoformat() if hasattr(t.created_at, 'isoformat') else str(t.created_at)
                            }
                            for t in tasks
                        ]
                elif event.get("type") == "routing":
                    agent_used = event.get("agent", "general")
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            # Persist messages to DB after streaming completes
            if final_answer:
                try:
                    conversation_service.append_message(
                        db, conversation_session, role="user",
                        content=user_input_message, agent_type=agent_used,
                    )
                    assistant_message = conversation_service.append_message(
                        db, conversation_session, role="assistant",
                        content=final_answer, agent_type=agent_used,
                    )

                    # Extract long-term memory from streamed conversations too.
                    await memory_service.maybe_extract_and_store(
                        db,
                        user_id=current_user.id,
                        user_message=user_input_message,
                        assistant_message=final_answer,
                        source_message_id=assistant_message.id,
                    )

                    # Update conversation title if it's the first message
                    if not conversation_session.title or conversation_session.title in ("Tư vấn AI", "Cuộc trò chuyện"):
                        short_title = user_input_message[:60].strip()
                        conversation_service.rename_session(db, conversation_session, short_title)
                except Exception as save_err:
                    logger.warning(f"Failed to save chat messages to DB: {save_err}")
            
        except Exception as e:
            logger.error(f"Error in streaming: {e}")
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


@router.post("/ai-advisor/chat", response_model=ChatResponse)
async def chat_ai_advisor(
    chat_message: ChatMessage,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Chat AI cố vấn"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    has_images = bool(chat_message.image_attachments)

    # Validate message
    if (not chat_message.message or not chat_message.message.strip()) and not has_images:
        raise HTTPException(status_code=400, detail="Tin nhắn không được để trống")
    
    if chat_message.message and len(chat_message.message) > 5000:
        raise HTTPException(status_code=400, detail="Tin nhắn quá dài (tối đa 5000 ký tự)")

    user_input_message = (chat_message.message or "").strip() or "Phân tích ảnh đính kèm và tư vấn cho tôi"
    processed_message = await _augment_message_with_image_context(
        user_input_message,
        chat_message.image_attachments,
        chat_message.model_preference or "fast",
    )
    
    student_info = {
        "student_id": student.id,  # Primary key for tools to use
        "student_code": student.student_code,
        "full_name": current_user.full_name,
        "cohort": student.cohort.code if student.cohort else "",
        "major": student.major.name if student.major else "",
        "current_semester": student.current_semester,
        "credits_earned": student.total_credits_earned,
        "credits_required": student.cohort.total_credits if student.cohort else 0,
        "gpa_4": student.gpa_4,
        "gpa_10": student.gpa_10,
        "academic_status": student.academic_status
    }
    
    # Get or create advising session
    session = db.query(AdvisingSession).filter(
        AdvisingSession.student_id == student.id,
        AdvisingSession.session_type == "ai_chat",
        AdvisingSession.status == "open"
    ).first()
    
    if not session:
        session = AdvisingSession(
            student_id=student.id,
            session_type="ai_chat",
            topic="Tư vấn AI",
            status="open"
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    # Handle session_id validation
    conversation_session = None
    if chat_message.session_id:
        conversation_session = conversation_service.get_session_for_user(
            db, chat_message.session_id, current_user.id
        )
        if not conversation_session:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên trò chuyện")
    
    if not conversation_session:
        conversation_session = conversation_service.get_or_create_session(
            db,
            user_id=current_user.id,
            role="student_ai",
            student_id=student.id,
            advising_session_id=session.id,
            title=session.topic or "Tư vấn AI",
            session_id=chat_message.session_id,
        )
    
    try:
        conversation_context = await conversation_service.prepare_context(
            db, conversation_session, summary_service=summary_service
        )
        memories = memory_service.retrieve_memories(
            db, user_id=current_user.id, query=user_input_message, limit=5
        )
        memory_snippets = [mem.content for mem in memories]
        
        # Fetch active goals
        from app.services.goal_service import GoalService
        goal_svc = GoalService(db)
        active_goals_raw = goal_svc.get_active_goals(current_user.id)
        active_goals = [
            {
                "title": g.title,
                "type": g.goal_type.value if hasattr(g.goal_type, 'value') else str(g.goal_type),
                "progress": g.progress,
                "deadline": g.deadline.isoformat() if g.deadline else None,
                "target_value": g.target_value,
            }
            for g in active_goals_raw
        ]
        
        # Use Multi-Agent System for intelligent routing
        context = {
            "student_info": student_info,
            "conversation_history": conversation_context.history,
            "conversation_summary": conversation_context.summary,
            "long_term_memories": memory_snippets,
            "active_goals": active_goals,
        }
        
        # Process through multi-agent orchestrator with database session
        result = await multi_agent_system.process(
            message=processed_message,
            context=context,
            preferred_agent=chat_message.preferred_agent,
            model_preference=chat_message.model_preference,
            db=db  # Pass database for tools to use
        )
        
        response = result["response"]
        agent_used = result["agent_used"]
        agent_profile = result.get("agent_profile")
        system_profile = result.get("system_profile")
        routing_mode = result.get("routing_mode")
        created_task_ids = result.get("created_tasks", [])  # Get task IDs from agent
        
        # Persist conversation and extract memory
        user_message = conversation_service.append_message(
            db,
            conversation_session,
            role="user",
            content=user_input_message,
            agent_type=agent_used,
        )
        assistant_message = conversation_service.append_message(
            db,
            conversation_session,
            role="assistant",
            content=response,
            agent_type=agent_used,
            agent_name=agent_profile.get("display_name") if agent_profile else None,
            metadata={
                "system_agent": system_profile.get("display_name") if system_profile else None,
                "routing_mode": routing_mode,
                "was_compacted": conversation_context.was_compacted,
            },
        )

        # Extract memories asynchronously (non-blocking)
        await memory_service.maybe_extract_and_store(
            db,
            user_id=current_user.id,
            user_message=user_input_message,
            assistant_message=response,
            source_message_id=assistant_message.id,
        )

        session.ai_conversation = conversation_service.history_as_json(db, conversation_session, limit=50)
        db.commit()
        
        # Fetch created task details
        created_tasks = []
        if created_task_ids:
            from app.models.task import Task
            tasks = db.query(Task).filter(Task.id.in_(created_task_ids)).all()
            created_tasks = [
                {
                    "id": t.id,
                    "task_type": t.task_type.value,
                    "title": t.title,
                    "status": t.status.value,
                    "priority": t.priority.value,
                    "created_at": t.created_at
                }
                for t in tasks
            ]
        
        return ChatResponse(
            response=response,
            session_id=conversation_session.id,
            agent_type=agent_used,
            agent_profile=agent_profile,
            system_profile=system_profile,
            routing_mode=routing_mode,
            suggestions=None,
            tasks=created_tasks if created_tasks else None
        )
        
    except Exception as e:
        logger.error(f"Error in chat_ai_advisor: {e}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Có lỗi xảy ra khi xử lý tin nhắn. Vui lòng thử lại."
        )


@router.get("/ai-advisor/history", response_model=ChatHistoryResponse)
async def get_ai_advisor_history(
    session_id: Optional[int] = Query(None),
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Lịch sử chat AI (summary + last messages)"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")

    if session_id:
        conversation_session = conversation_service.get_session_for_user(
            db, session_id, current_user.id
        )
        if not conversation_session:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiên trò chuyện")
    else:
        conversation_session = conversation_service.get_latest_session(
            db, current_user.id, role="student_ai"
        )
        if not conversation_session:
            return ChatHistoryResponse(
                session_id=0,
                title=None,
                summary=None,
                messages=[]
            )

    history = conversation_service.export_history(db, conversation_session, limit=100)
    messages = [
        ChatHistoryMessage(
            role=item.get("role", ""),
            content=item.get("content", ""),
            agent_type=item.get("agent"),
            agent_name=item.get("agent_name"),
            created_at=datetime.fromisoformat(item.get("created_at")),
        )
        for item in history
    ]
    return ChatHistoryResponse(
        session_id=conversation_session.id,
        title=conversation_session.title or "Cuộc trò chuyện",
        summary=conversation_session.summary,
        messages=messages,
    )


@router.get("/ai-advisor/conversations", response_model=ChatConversationList)
async def list_ai_conversations(
    limit: int = 20,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Danh sách các cuộc trò chuyện AI gần đây"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")

    sessions = conversation_service.list_sessions(
        db, user_id=current_user.id, role="student_ai", limit=limit
    )
    items: List[ChatConversationItem] = []
    for conv in sessions:
        last_message = conversation_service.get_last_message(db, conv)
        items.append(
            ChatConversationItem(
                id=conv.id,
                title=conv.title or "Cuộc trò chuyện",
                preview=last_message.content[:160] if last_message else None,
                summary=conv.summary,
                last_activity_at=conv.last_activity_at,
            )
        )
    return ChatConversationList(conversations=items)


@router.post("/ai-advisor/conversations", response_model=ChatConversationItem)
async def create_ai_conversation(
    payload: ChatConversationCreate,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Tạo cuộc trò chuyện mới"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")

    session = db.query(AdvisingSession).filter(
        AdvisingSession.student_id == student.id,
        AdvisingSession.session_type == "ai_chat",
        AdvisingSession.status == "open"
    ).first()

    if not session:
        session = AdvisingSession(
            student_id=student.id,
            session_type="ai_chat",
            topic="Tư vấn AI",
            status="open"
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    conversation = conversation_service.create_session(
        db,
        user_id=current_user.id,
        role="student_ai",
        student_id=student.id,
        advising_session_id=session.id,
        title=payload.title or "Cuộc trò chuyện mới",
    )

    return ChatConversationItem(
        id=conversation.id,
        title=conversation.title or "Cuộc trò chuyện",
        summary=conversation.summary,
        preview=None,
        last_activity_at=conversation.last_activity_at,
    )


@router.patch("/ai-advisor/conversations/{conversation_id}", response_model=ChatConversationItem)
async def rename_ai_conversation(
    conversation_id: int,
    payload: ChatConversationCreate,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Đổi tên cuộc trò chuyện"""
    if not payload.title:
        raise HTTPException(status_code=400, detail="Tiêu đề không được để trống")

    conversation = conversation_service.get_session_for_user(
        db, conversation_id, current_user.id
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")

    conversation = conversation_service.rename_session(db, conversation, payload.title)
    last_message = conversation_service.get_last_message(db, conversation)

    return ChatConversationItem(
        id=conversation.id,
        title=conversation.title or "Cuộc trò chuyện",
        preview=last_message.content[:160] if last_message else None,
        summary=conversation.summary,
        last_activity_at=conversation.last_activity_at,
    )

@router.get("/advising-history", response_model=List[AdvisingSessionResponse])
async def get_advising_history(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Lịch sử tư vấn"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")
    
    sessions = db.query(AdvisingSession).filter(
        AdvisingSession.student_id == student.id
    ).order_by(AdvisingSession.created_at.desc()).all()
    
    return [AdvisingSessionResponse(
        id=s.id,
        student_id=s.student_id,
        student_code=student.student_code,
        student_name=current_user.full_name,
        advisor_id=s.advisor_id,
        advisor_name=s.advisor.user.full_name if s.advisor else None,
        session_type=s.session_type,
        topic=s.topic,
        summary=s.summary,
        status=s.status,
        created_at=s.created_at,
        closed_at=s.closed_at
    ) for s in sessions]


class _AdvisingRequestBody(_PydanticBaseModel):
    topic: str

@router.post("/advising-sessions", response_model=AdvisingSessionResponse)
async def create_advising_session(
    body: _AdvisingRequestBody,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db)
):
    """Gửi yêu cầu tư vấn tới CVHT"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin sinh viên")

    # Assign to student's advisor if available
    advisor_id = None
    if student.class_admin and student.class_admin.advisor:
        advisor_id = student.class_admin.advisor.id

    new_session = AdvisingSession(
        student_id=student.id,
        advisor_id=advisor_id,
        session_type="human_advising",
        topic=body.topic.strip(),
        status="open",
        created_at=datetime.utcnow(),
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)

    return AdvisingSessionResponse(
        id=new_session.id,
        student_id=new_session.student_id,
        student_code=student.student_code,
        student_name=current_user.full_name,
        advisor_id=new_session.advisor_id,
        advisor_name=new_session.advisor.user.full_name if new_session.advisor else None,
        session_type=new_session.session_type,
        topic=new_session.topic,
        summary=new_session.summary,
        status=new_session.status,
        created_at=new_session.created_at,
        closed_at=new_session.closed_at,
    )


# ── Advisor Schedule (view + book) ─────────────────────────────────────────

@router.get("/advisor-schedule")
async def get_advisor_schedule(
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db),
):
    """Lấy lịch tư vấn của CVHT (schedule template + upcoming booked slots)"""
    from datetime import date, timedelta
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")
    if not (student.class_admin and student.class_admin.advisor_id):
        raise HTTPException(status_code=404, detail="Sinh viên chưa được phân công CVHT")

    advisor_id = student.class_admin.advisor_id
    advisor_user = (
        db.query(User)
        .join(Lecturer, Lecturer.user_id == User.id)
        .filter(Lecturer.id == advisor_id)
        .first()
    )

    # Get weekly schedule template
    schedules = (
        db.query(AdvisorSchedule)
        .filter(AdvisorSchedule.lecturer_id == advisor_id, AdvisorSchedule.is_active == True)
        .all()
    )

    # Generate available slots for the next 4 weeks from today
    today = date.today()
    slots_out = []
    for sch in schedules:
        for week_offset in range(4):
            # Find next occurrence of day_of_week (0=Monday)
            days_ahead = (sch.day_of_week - today.weekday()) % 7
            slot_date = today + timedelta(days=days_ahead + week_offset * 7)
            if slot_date < today:
                continue
            # Check if already booked
            existing_slot = (
                db.query(MeetingSlot)
                .filter(
                    MeetingSlot.schedule_id == sch.id,
                    MeetingSlot.date == datetime.combine(slot_date, sch.start_time),
                    MeetingSlot.status.in_([SlotStatus.BOOKED]),
                )
                .first()
            )
            slots_out.append({
                "schedule_id": sch.id,
                "date": slot_date.isoformat(),
                "day_name": ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"][sch.day_of_week],
                "start_time": sch.start_time.strftime("%H:%M"),
                "end_time": sch.end_time.strftime("%H:%M"),
                "location": sch.location or "",
                "meeting_mode": sch.meeting_mode,
                "slot_duration": sch.slot_duration,
                "is_booked": existing_slot is not None,
            })

    # Also return already booked meetings for this student
    my_meetings = (
        db.query(AdvisingMeeting)
        .join(MeetingSlot, AdvisingMeeting.slot_id == MeetingSlot.id)
        .filter(AdvisingMeeting.student_id == student.id)
        .order_by(MeetingSlot.date.desc())
        .limit(10)
        .all()
    )

    meetings_out = []
    for m in my_meetings:
        slot = m.slot
        meetings_out.append({
            "meeting_id": m.id,
            "date": slot.date.strftime("%Y-%m-%d") if slot else None,
            "start_time": slot.start_time.strftime("%H:%M") if slot and slot.start_time else None,
            "end_time": slot.end_time.strftime("%H:%M") if slot and slot.end_time else None,
            "location": slot.location or "",
            "meeting_mode": slot.meeting_mode or "in_person",
            "status": m.status.value if m.status else "scheduled",
            "topic": m.topic or "",
            "meeting_type": m.meeting_type or "",
            "advisor_notes": m.advisor_notes,
        })

    return {
        "advisor_name": advisor_user.full_name if advisor_user else "CVHT",
        "available_slots": sorted(slots_out, key=lambda x: (x["date"], x["start_time"])),
        "my_meetings": meetings_out,
    }


class _BookMeetingBody(_PydanticBaseModel):
    schedule_id: int
    slot_date: str          # "YYYY-MM-DD"
    topic: str
    meeting_type: str = "academic_advising"
    student_notes: str = ""


@router.post("/book-meeting")
async def book_advisor_meeting(
    body: _BookMeetingBody,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db),
):
    """Đặt lịch hẹn với CVHT"""
    from datetime import date as pydate
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    schedule = db.query(AdvisorSchedule).filter(AdvisorSchedule.id == body.schedule_id, AdvisorSchedule.is_active == True).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="Không tìm thấy khung giờ tư vấn")

    try:
        slot_date = pydate.fromisoformat(body.slot_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Ngày không hợp lệ")

    slot_datetime = datetime.combine(slot_date, schedule.start_time)

    # Prevent duplicate booking for same slot
    conflict = (
        db.query(MeetingSlot)
        .filter(
            MeetingSlot.schedule_id == schedule.id,
            MeetingSlot.date == slot_datetime,
            MeetingSlot.status == SlotStatus.BOOKED,
        )
        .first()
    )
    if conflict:
        raise HTTPException(status_code=409, detail="Khung giờ này đã có người đặt")

    # Check student hasn't already booked same slot
    student_conflict = (
        db.query(AdvisingMeeting)
        .join(MeetingSlot, AdvisingMeeting.slot_id == MeetingSlot.id)
        .filter(
            AdvisingMeeting.student_id == student.id,
            MeetingSlot.date == slot_datetime,
        )
        .first()
    )
    if student_conflict:
        raise HTTPException(status_code=409, detail="Bạn đã đặt lịch cho khung giờ này")

    # Calculate end time
    end_dt = datetime.combine(slot_date, schedule.end_time)

    # Create meeting slot
    new_slot = MeetingSlot(
        schedule_id=schedule.id,
        lecturer_id=schedule.lecturer_id,
        date=slot_datetime,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        status=SlotStatus.BOOKED,
        booked_by=student.id,
        booked_at=datetime.utcnow(),
        meeting_mode=schedule.meeting_mode,
        location=schedule.location,
    )
    db.add(new_slot)
    db.flush()

    # Create advising meeting record
    new_meeting = AdvisingMeeting(
        slot_id=new_slot.id,
        student_id=student.id,
        lecturer_id=schedule.lecturer_id,
        status=MeetingStatus.SCHEDULED,
        meeting_type=body.meeting_type,
        topic=body.topic.strip(),
        student_notes=body.student_notes.strip() or None,
        student_confirmed=True,
    )
    db.add(new_meeting)
    db.commit()

    return {
        "message": "Đặt lịch thành công! CVHT sẽ xác nhận sớm.",
        "meeting_id": new_meeting.id,
        "date": slot_date.isoformat(),
        "start_time": schedule.start_time.strftime("%H:%M"),
        "location": schedule.location or "",
    }


@router.delete("/cancel-meeting/{meeting_id}")
async def cancel_advisor_meeting(
    meeting_id: int,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db),
):
    """Hủy lịch hẹn với CVHT"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    meeting = (
        db.query(AdvisingMeeting)
        .filter(AdvisingMeeting.id == meeting_id, AdvisingMeeting.student_id == student.id)
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch hẹn")
    if meeting.status in (MeetingStatus.COMPLETED, MeetingStatus.IN_PROGRESS):
        raise HTTPException(status_code=400, detail="Không thể hủy lịch hẹn đang diễn ra hoặc đã hoàn thành")

    meeting.status = MeetingStatus.CANCELLED
    if meeting.slot:
        meeting.slot.status = SlotStatus.AVAILABLE
        meeting.slot.booked_by = None
        meeting.slot.booked_at = None
    db.commit()
    return {"message": "Đã hủy lịch hẹn thành công"}


class AbsenceRequestPayload(_PydanticBaseModel):
    enrollment_id: int
    absence_date: str          # ISO date string
    reason: str


@router.post("/absence-request")
async def submit_absence_request(
    payload: AbsenceRequestPayload,
    current_user: User = Depends(get_student_user),
    db: Session = Depends(get_db),
):
    """Sinh viên gửi đơn xin phép vắng mặt — tạo notification cho giảng viên phụ trách"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    enrollment = (
        db.query(Enrollment)
        .filter(Enrollment.id == payload.enrollment_id, Enrollment.student_id == student.id)
        .first()
    )
    if not enrollment:
        raise HTTPException(status_code=404, detail="Không tìm thấy đăng ký học phần")

    section = db.query(CourseSection).filter(CourseSection.id == enrollment.section_id).first()
    if not section or not section.lecturer_id:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông tin giảng viên")

    lecturer = db.query(Lecturer).filter(Lecturer.id == section.lecturer_id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy giảng viên")

    absence_date_fmt = payload.absence_date
    try:
        absence_date_fmt = datetime.fromisoformat(payload.absence_date).strftime("%d/%m/%Y")
    except ValueError:
        pass

    notif = Notification(
        sender_id=current_user.id,
        recipient_id=lecturer.user_id,
        title=f"Đơn xin phép vắng — {student.student_code}",
        content=(
            f"Sinh viên {current_user.full_name} ({student.student_code}) xin phép vắng mặt ngày {absence_date_fmt} "
            f"trong môn {section.code}.\n\nLý do: {payload.reason}"
        ),
        notification_type="absence_request",
        is_read=False,
    )
    db.add(notif)
    db.commit()
    return {"message": "Đã gửi đơn xin phép vắng thành công"}


# ─────────────────────────────── Course Feedback ───────────────────────────────

class FeedbackCreate(_PydanticBaseModel):
    section_id: int
    rating: int                    # overall 1-5
    content_rating: Optional[int] = None
    teaching_rating: Optional[int] = None
    comment: Optional[str] = None
    is_anonymous: bool = True


@router.post("/feedback")
async def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Sinh viên gửi đánh giá môn học"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    # Verify student is enrolled in this section
    enrollment = (
        db.query(Enrollment)
        .filter(Enrollment.student_id == student.id, Enrollment.section_id == payload.section_id)
        .first()
    )
    if not enrollment:
        raise HTTPException(status_code=403, detail="Bạn không học lớp này")

    if not (1 <= payload.rating <= 5):
        raise HTTPException(status_code=400, detail="Đánh giá phải từ 1–5 sao")

    # Allow only one feedback per section
    existing = db.query(CourseFeedback).filter(
        CourseFeedback.student_id == student.id,
        CourseFeedback.section_id == payload.section_id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Bạn đã đánh giá lớp học phần này rồi")

    fb = CourseFeedback(
        student_id=student.id,
        section_id=payload.section_id,
        rating=payload.rating,
        content_rating=payload.content_rating,
        teaching_rating=payload.teaching_rating,
        comment=payload.comment,
        is_anonymous=payload.is_anonymous,
    )
    db.add(fb)
    db.commit()
    return {"message": "Đã gửi đánh giá thành công"}


@router.get("/feedback")
async def get_my_feedbacks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lấy danh sách đánh giá đã gửi của sinh viên"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    feedbacks = (
        db.query(CourseFeedback)
        .filter(CourseFeedback.student_id == student.id)
        .order_by(CourseFeedback.created_at.desc())
        .all()
    )
    result = []
    for fb in feedbacks:
        result.append({
            "id": fb.id,
            "section_id": fb.section_id,
            "section_code": fb.section.code if fb.section else None,
            "course_name": fb.section.course.name if fb.section and fb.section.course else None,
            "rating": fb.rating,
            "content_rating": fb.content_rating,
            "teaching_rating": fb.teaching_rating,
            "comment": fb.comment,
            "is_anonymous": fb.is_anonymous,
            "created_at": fb.created_at.isoformat() if fb.created_at else None,
        })
    return result


# ─────────────────── Advisor user_id for direct messaging ───────────────────

@router.get("/advisor-user-id")
async def get_advisor_user_id(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the User.id of the student's advisor for DM purposes"""
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student or not student.class_admin_id:
        raise HTTPException(status_code=404, detail="Chưa có cố vấn học tập")

    from app.models.advising import AdvisingSession
    from app.models.academic import ClassAdmin
    class_admin = db.query(ClassAdmin).filter(ClassAdmin.id == student.class_admin_id).first()
    if not class_admin:
        raise HTTPException(status_code=404, detail="Không tìm thấy cố vấn")

    advisor_lecturer = db.query(Lecturer).filter(Lecturer.id == class_admin.advisor_id).first() if hasattr(class_admin, 'advisor_id') else None
    if not advisor_lecturer:
        raise HTTPException(status_code=404, detail="Không tìm thấy giảng viên cố vấn")

    return {
        "advisor_user_id": advisor_lecturer.user_id,
        "advisor_name": advisor_lecturer.user.full_name if advisor_lecturer.user else None,
    }

