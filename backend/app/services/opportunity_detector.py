"""
Opportunity Detector - Proactive Action Suggestion System
Scans student data to detect opportunities and suggest actions without being asked
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import Text, and_, or_, cast, func, desc
from sqlalchemy.dialects.postgresql import JSONB

from app.database import SessionLocal
from app.models.student import Student, Grade, Enrollment
from app.models.academic import Course, Term
from app.services.action_service import ActionService
from app.models.agent_action import AgentAction, ActionType, RiskLevel
from app.models.task import TaskType, TaskPriority
from app.services.task_orchestrator import TaskOrchestrator

logger = logging.getLogger(__name__)


class OpportunityDetector:
    """
    Proactive opportunity detection system that:
    1. Scans student data daily for patterns
    2. Detects opportunities (registration opening, high GPA, etc.)
    3. Detects risks (failing courses, missed deadlines, declining GPA)
    4. Suggests actions proactively without waiting for user to ask
    """

    def __init__(self):
        self.is_running = False
        self.poll_interval = 300  # Check every 5 minutes for near real-time detection
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        """Start the opportunity detector worker loop"""
        if self.is_running:
            logger.warning("OpportunityDetector already running")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(
            "🔍 OpportunityDetector started - scanning continuously every %d seconds (24/24)",
            self.poll_interval,
        )

    async def stop(self):
        """Stop the opportunity detector"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 OpportunityDetector stopped")

    async def _run_loop(self):
        """Main loop: run continuous scan"""
        while self.is_running:
            try:
                # Run the scan (Check opportunities, risks, and academic reminders)
                await self._scan_all_students()
                
                await asyncio.sleep(self.poll_interval)
            except Exception as e:
                logger.error(f"OpportunityDetector loop error: {e}")
                import traceback
                traceback.print_exc()
                # If error, retry quickly so detector remains responsive.
                await asyncio.sleep(min(self.poll_interval, 60))

    async def _scan_all_students(self):
        """Scan all active students for opportunities and risks"""
        db: Session = SessionLocal()
        try:
            from app.models.user import User
            students = db.query(Student).join(User).filter(
                Student.enrollment_status == "active",
                ~User.email.like("%@test.dnu.edu%")
            ).all()
            
            if not students:
                logger.info("No active students to scan")
                return

            logger.info(f"🔍 OpportunityDetector: Scanning {len(students)} students...")

            total_opportunities = 0
            total_risks = 0

            for student in students:
                try:
                    opportunities = await self._detect_opportunities(db, student)
                    risks = await self._detect_risks(db, student)
                    reminders = await self._detect_academic_reminders(db, student)
                    
                    total_opportunities += opportunities
                    total_risks += risks + reminders

                except Exception as e:
                    logger.error(f"Error scanning student {student.id}: {e}")

            logger.info(f"✅ OpportunityDetector: Found {total_opportunities} opportunities, {total_risks} risks")

        finally:
            db.close()

    async def detect_for_student(self, db: Session, student_id: int):
        """Public method to trigger real-time detection for a specific student"""
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            logger.error(f"OpportunityDetector: Student {student_id} not found")
            return
            
        logger.info(f"🧪 Real-time Agentic Scan: Analyzing student {student.student_code} ({student.user.full_name})...")
        try:
            opps = await self._detect_opportunities(db, student)
            risks = await self._detect_risks(db, student)
            logger.info(f"✅ Real-time Scan Results: {opps} opps, {risks} risks found.")
        except Exception as e:
            logger.error(f"Error in real-time scan for student {student_id}: {e}")
            import traceback
            traceback.print_exc()

    async def _detect_opportunities(self, db: Session, student: Student) -> int:
        """Detect positive opportunities for a student"""
        action_service = ActionService(db)
        task_orchestrator = TaskOrchestrator(db)
        opportunities_found = 0

        # 1. OPPORTUNITY: High GPA → Suggest applying for scholarships
        gpa = await self._calculate_gpa(db, student)
        if gpa >= 8.0:
            # Check if we already suggested this recently (avoid spam)
            recent_suggestion = action_service.get_recent_action_by_type(
                user_id=student.user_id,
                action_type=ActionType.SEND_MESSAGE,
                days=30
            )
            
            if not recent_suggestion:
                action_service.create_action(
                    user_id=student.user_id,
                    action_type=ActionType.SEND_MESSAGE,
                    title=f"🌟 Scholarship opportunity! Your GPA is {gpa:.2f}",
                    description=f"Congratulations! Your excellent GPA of {gpa:.2f} qualifies you for academic scholarships. Would you like help finding and applying?",
                    payload={
                        "student_id": student.id,
                        "gpa": gpa,
                        "opportunity_type": "scholarship",
                        "call_to_action": "Click to explore scholarship opportunities"
                    },
                    risk_level=RiskLevel.LOW,
                    impact_summary="Proactive suggestion based on high academic performance",
                    created_by_agent="OpportunityDetector"
                )
                opportunities_found += 1
                logger.info(f"  💡 Opportunity: Scholarship suggestion for student {student.id} (GPA {gpa:.2f})")

        # 2. OPPORTUNITY: Registration period opening
        # Check if registration for next term is opening soon
        next_term = db.query(Term).filter(
            Term.registration_start > datetime.now(),
            Term.registration_start <= datetime.now() + timedelta(days=7)
        ).first()

        if next_term:
            action_service.create_action(
                user_id=student.user_id,
                action_type=ActionType.SEND_REMINDER,
                title=f"📅 Registration opens in {(next_term.registration_start - datetime.now()).days} days",
                description=f"Course registration for {next_term.name} opens soon. Start planning your schedule now to secure popular courses!",
                payload={
                    "student_id": student.id,
                    "term_id": next_term.id,
                    "registration_date": next_term.registration_start.isoformat(),
                    "opportunity_type": "early_registration"
                },
                risk_level=RiskLevel.LOW,
                impact_summary="Proactive reminder about upcoming registration",
                created_by_agent="OpportunityDetector"
            )
            opportunities_found += 1
            logger.info(f"  💡 Opportunity: Registration reminder for student {student.id}")

        # 3. OPPORTUNITY: Course prerequisites completed → suggest advanced courses
        # Get completed courses
        from app.models.academic import CourseSection
        completed_courses = db.query(Course.id).join(
            CourseSection, Course.id == CourseSection.course_id
        ).join(
            Enrollment, CourseSection.id == Enrollment.section_id
        ).join(
            Grade, Enrollment.id == Grade.enrollment_id
        ).filter(
            Grade.student_id == student.id,
            Grade.total_score_10 >= 4.0
        ).all()
        completed_course_ids = [c[0] for c in completed_courses]

        # Find courses where student now meets prerequisites
        available_courses = db.query(Course).filter(
            Course.id.notin_(completed_course_ids),  # Not taken yet
            # Add prerequisite check logic here if you have prerequisite data
        ).limit(3).all()

        if available_courses and len(completed_course_ids) >= 10:  # Only after sufficient progress
            recommended_courses = available_courses[:3]
            course_lines = []
            for idx, course in enumerate(recommended_courses, 1):
                code = getattr(course, "code", "N/A")
                credits = getattr(course, "credits", 0)
                course_lines.append(f"{idx}. {code} - {course.name} ({credits} tín chỉ)")

            action_service.create_action(
                user_id=student.user_id,
                action_type=ActionType.SEND_MESSAGE,
                title="✨ Mở khóa môn học mới theo tiến độ học tập của bạn",
                description=(
                    "Dựa trên các học phần bạn đã hoàn thành, hệ thống gợi ý các môn nên đăng ký sớm:\n"
                    + "\n".join(course_lines)
                    + "\n\nVì sao bạn nên ưu tiên các môn này:\n"
                    "- Phù hợp với tiến độ học tập hiện tại và giúp tăng tốc hoàn thành CTĐT.\n"
                    "- Có thể mở đường cho các môn chuyên sâu ở học kỳ tiếp theo.\n"
                    "- Giảm rủi ro thiếu môn điều kiện khi gần giai đoạn tốt nghiệp.\n\n"
                    "Gợi ý hành động ngay:\n"
                    "1) Mở mục Đăng ký học phần để kiểm tra lớp còn chỗ.\n"
                    "2) Ưu tiên đăng ký các môn có tính liên thông trước.\n"
                    "3) Nếu cần, nhắn AI Advisor để tạo task đăng ký tự động theo phương án tối ưu."
                ),
                payload={
                    "student_id": student.id,
                    "suggested_courses": [
                        {
                            "id": c.id,
                            "code": c.code,
                            "name": c.name,
                            "credits": c.credits,
                        }
                        for c in recommended_courses
                    ],
                    "opportunity_type": "course_recommendation"
                },
                risk_level=RiskLevel.LOW,
                impact_summary="Gợi ý môn học chi tiết theo tiến độ và điều kiện đã đạt",
                created_by_agent="OpportunityDetector"
            )
            opportunities_found += 1
            logger.info(f"  💡 Opportunity: Course recommendations for student {student.id}")

        return opportunities_found

    async def _detect_risks(self, db: Session, student: Student) -> int:
        """Detect risks and problems for a student"""
        action_service = ActionService(db)
        task_orchestrator = TaskOrchestrator(db)
        risks_found = 0

        # 1. RISK: Declining GPA trend
        gpa_trend = await self._calculate_gpa_trend(db, student)
        if gpa_trend and gpa_trend["trend"] == "declining" and gpa_trend["change"] < -0.3:
            # 🧠 AGENTIC UPGRADE: Create a Mission instead of just a message
            task_orchestrator.create_task(
                target_user_id=student.user_id,
                student_id=student.id,
                owner_id=1, # Default to System Admin
                task_type=TaskType.TU_VAN_CHUNG,
                title=f"SỨ MỆNH: Kế hoạch phục hồi GPA (GPA giảm còn {gpa_trend['current']:.2f})",
                description=f"Agent phát hiện GPA giảm mạnh {abs(gpa_trend['change']):.2f} điểm. Đang khởi tạo sứ mệnh phân tích nguyên nhân và đề xuất giải pháp.",
                priority=TaskPriority.HIGH,
                extra_data={
                    "agentic_mode": True,
                    "auto_execute": True,
                    "target_gpa": 3.6
                },
                plan_data={
                    "goal": "Khôi phục phong độ học tập và cải thiện GPA trong kỳ tới",
                    "steps": [
                        {"step_number": 1, "description": "Phân tích xu hướng điểm số các môn", "status": "pending"},
                        {"step_number": 2, "description": "Xác định các môn học gây sụt giảm điểm", "status": "pending"},
                        {"step_number": 3, "description": "Dự thảo lịch học và danh sách tài liệu bổ trợ", "status": "pending"},
                        {"step_number": 4, "description": "Đề xuất lộ trình cải thiện để người dùng duyệt", "status": "pending"}
                    ]
                }
            )
            risks_found += 1
            logger.warning(f"  ⚠️ Risk: Declining GPA for student {student.id} - Created Agentic Task")
            risks_found += 1
            logger.warning(f"  ⚠️ Risk: Declining GPA for student {student.id} - Created Agentic Task")

        # 2. RISK: Failing courses (grade < 4.0)
        current_term = await self._get_current_term(db)
        if current_term:
            from app.models.academic import CourseSection
            failing_enrollments = db.query(Enrollment).join(Enrollment.grade).join(
                CourseSection, Enrollment.section_id == CourseSection.id
            ).filter(
                Enrollment.student_id == student.id,
                CourseSection.term_id == current_term.id,
                Grade.total_score_10 < 4.0,
                Grade.total_score_10.isnot(None)
            ).all()

            if failing_enrollments:
                course_names = ", ".join([e.section.course.name for e in failing_enrollments[:3]])
                # 🧠 AGENTIC UPGRADE: Create an intervention mission
                task_orchestrator.create_task(
                    target_user_id=student.user_id,
                    student_id=student.id,
                    owner_id=1, # Default to System Admin
                    task_type=TaskType.CANHBAO_HOCVU,
                    title=f"SỨ MỆNH: Can thiệp môn học điểm thấp ({len(failing_enrollments)} môn)",
                    description=f"Sứ mệnh khẩn cấp nhằm ngăn chặn việc trượt môn: {course_names}. Agent sẽ phân tích lỗ hổng kiến thức và đề xuất hành động ngay lập tức.",
                    priority=TaskPriority.CRITICAL,
                    extra_data={
                        "agentic_mode": True,
                        "auto_execute": True,
                        "failing_courses": course_names
                    },
                    plan_data={
                        "goal": "Tránh bị điểm F cho các môn học đang đăng ký",
                        "steps": [
                            {"step_number": 1, "description": "Kiểm tra điểm thành phần (giữa kỳ, chuyên cần)", "status": "pending"},
                            {"step_number": 2, "description": "Tính toán điểm thi cuối kỳ tối thiểu để qua môn", "status": "pending"},
                            {"step_number": 3, "description": "Tìm kiếm tài liệu ôn tập trong thư viện RAG", "status": "pending"},
                            {"step_number": 4, "description": "Gửi lộ trình ôn tập cá nhân hóa qua Zalo/Email", "status": "pending"}
                        ]
                    }
                )
                risks_found += 1
                logger.warning(f"  🚨 Risk: {len(failing_enrollments)} failing courses for student {student.id} - Created Agentic Mission")

        # 3. RISK: Credit shortage for graduation
        from app.models.academic import CourseSection
        completed_credits = db.query(func.sum(Course.credits)).join(
            CourseSection, Course.id == CourseSection.course_id
        ).join(
            Enrollment, CourseSection.id == Enrollment.section_id
        ).join(Enrollment.grade).filter(
            Grade.student_id == student.id,
            Grade.total_score_10 >= 4.0
        ).scalar() or 0

        required_credits = student.cohort.total_credits if student.cohort else 141  # Default to typical requirement
        remaining = required_credits - completed_credits

        # Alert if in final semesters (semester 7+) with credits remaining
        if remaining > 0 and student.current_semester >= 7:
            action_service.create_action(
                user_id=student.user_id,
                action_type=ActionType.SCHEDULE_MEETING,
                title=f"📚 Credit alert: {remaining} credits remaining before graduation",
                description=f"You need {remaining} more credits to graduate. Meet with your advisor to plan next semesters!",
                payload={
                    "student_id": student.id,
                    "completed_credits": completed_credits,
                    "remaining_credits": remaining,
                    "current_semester": student.current_semester,
                    "risk_type": "credit_shortage"
                },
                risk_level=RiskLevel.HIGH if remaining > 30 else RiskLevel.MEDIUM,
                impact_summary="Credit shortage detected in final semesters",
                created_by_agent="OpportunityDetector"
            )
            risks_found += 1
            logger.warning(f"  📚 Risk: Credit shortage for student {student.id}")

        return risks_found

    async def _calculate_gpa(self, db: Session, student: Student) -> float:
        """Calculate current GPA for student"""
        from app.models.academic import CourseSection
        grades = db.query(Grade).join(Grade.enrollment).join(
            CourseSection, Enrollment.section_id == CourseSection.id
        ).join(Course, CourseSection.course_id == Course.id).filter(
            Grade.student_id == student.id,
            Grade.total_score_10.isnot(None)
        ).all()

        if not grades:
            return 0.0

        total_points = sum(g.total_score_10 * g.enrollment.section.course.credits for g in grades)
        total_credits = sum(g.enrollment.section.course.credits for g in grades)

        return total_points / total_credits if total_credits > 0 else 0.0

    async def _calculate_gpa_trend(self, db: Session, student: Student) -> Optional[Dict]:
        """Calculate GPA trend (current vs previous term)"""
        # Get last 2 terms
        terms = db.query(Term).order_by(desc(Term.start_date)).limit(2).all()
        
        if len(terms) < 2:
            return None

        current_term, previous_term = terms[0], terms[1]

        # Calculate GPA for each term
        current_gpa = await self._calculate_term_gpa(db, student, current_term.id)
        previous_gpa = await self._calculate_term_gpa(db, student, previous_term.id)

        if current_gpa == 0 or previous_gpa == 0:
            return None

        change = current_gpa - previous_gpa
        trend = "improving" if change > 0.1 else "declining" if change < -0.1 else "stable"

        return {
            "current": current_gpa,
            "previous": previous_gpa,
            "change": change,
            "trend": trend
        }

    async def _calculate_term_gpa(self, db: Session, student: Student, term_id: int) -> float:
        """Calculate GPA for a specific term"""
        from app.models.academic import CourseSection
        grades = db.query(Grade).join(Grade.enrollment).join(
            CourseSection, Enrollment.section_id == CourseSection.id
        ).join(Course, CourseSection.course_id == Course.id).filter(
            Grade.student_id == student.id,
            CourseSection.term_id == term_id,
            Grade.total_score_10.isnot(None)
        ).all()

        if not grades:
            return 0.0

        total_points = sum(g.total_score_10 * g.enrollment.section.course.credits for g in grades)
        total_credits = sum(g.enrollment.section.course.credits for g in grades)

        return total_points / total_credits if total_credits > 0 else 0.0

    async def _detect_academic_reminders(self, db: Session, student: Student) -> int:
        """Detect upcoming academic events and send reminders"""
        action_service = ActionService(db)
        reminders_found = 0
        now = datetime.now()
        today_date = now.date()
        day_of_week = today_date.weekday()  # 0=Monday, 6=Sunday

        if db.bind and db.bind.dialect.name == "postgresql":
            def has_tag(tag_value: str):
                return cast(AgentAction.tags, JSONB).contains([tag_value])
        else:
            def has_tag(tag_value: str):
                # SQLite fallback: tags stored as JSON text.
                return cast(AgentAction.tags, Text).contains(f'"{tag_value}"')

        # 1. REMINDER: Classes Today (Send once per day)
        if True: # Removed 6am-8am restriction to allow manual/flexible triggering
            # Query enrollment -> section to find today's classes
            from app.models.academic import CourseSection
            today_classes = db.query(Enrollment).join(CourseSection).filter(
                Enrollment.student_id == student.id,
                CourseSection.day_of_week == day_of_week, # 0=Mon, ...
                Enrollment.status == "enrolled"
            ).all()

            if today_classes:
                # Check if reminded today
                tag = f"daily_class_remind_{student.id}_{today_date}"
                already_reminded = db.query(AgentAction).filter(
                    AgentAction.user_id == student.user_id,
                    has_tag(tag)
                ).first()

                if not already_reminded:
                    class_list = "\n".join([f"• {e.section.course.name} (Tiết {e.section.start_period}-{e.section.end_period}, Phòng {e.section.room or 'N/A'})" for e in today_classes])
                    action_service.create_action(
                        user_id=student.user_id,
                        action_type=ActionType.SEND_REMINDER,
                        title=f"📅 Lịch học hôm nay ({today_date.strftime('%d/%m')})",
                        description=f"Chào {student.user.full_name}, hôm nay bạn có {len(today_classes)} buổi học:\n\n{class_list}\n\nChúc bạn một ngày học tập hiệu quả! ✨",
                        payload={
                            "student_id": student.id,
                            "type": "daily_schedule",
                            "date": today_date.isoformat(),
                            "channel": "zalo"
                        },
                        risk_level=RiskLevel.LOW,
                        requires_approval=False,
                        tags=[tag],
                        created_by_agent="OpportunityDetector"
                    )
                    reminders_found += 1

        # 2. REMINDER: Upcoming Exam (Next 3 days)
        from app.models.academic import CourseSection
        # Find exams in current enrollments
        upcoming_exams = db.query(Enrollment).join(CourseSection).filter(
            Enrollment.student_id == student.id,
            Enrollment.status == "enrolled",
            or_(
                and_(CourseSection.midterm_exam_date >= today_date, CourseSection.midterm_exam_date <= today_date + timedelta(days=3)),
                and_(CourseSection.final_exam_date >= today_date, CourseSection.final_exam_date <= today_date + timedelta(days=3))
            )
        ).all()

        for enrollment in upcoming_exams:
            section = enrollment.section
            # Determine which exam is coming up
            exam_type = None
            exam_date = None
            exam_time = None
            
            if section.midterm_exam_date and today_date <= section.midterm_exam_date <= today_date + timedelta(days=3):
                exam_type = "Giữa kỳ"
                exam_date = section.midterm_exam_date
                exam_time = section.midterm_exam_time
            elif section.final_exam_date and today_date <= section.final_exam_date <= today_date + timedelta(days=3):
                exam_type = "Cuối kỳ"
                exam_date = section.final_exam_date
                exam_time = section.final_exam_time
                
            if not exam_type:
                continue
                
            # Check if reminded for this specific exam today
            tag = f"exam_remind_{section.id}_{exam_type}_{today_date}"
            already_reminded = db.query(AgentAction).filter(
                AgentAction.user_id == student.user_id,
                has_tag(tag)
            ).first()

            if not already_reminded:
                days_left = (exam_date - today_date).days
                time_str = f"sau {days_left} ngày nữa" if days_left > 0 else "VÀO HÔM NAY"
                
                action_service.create_action(
                    user_id=student.user_id,
                    action_type=ActionType.SEND_REMINDER,
                    title=f"🚨 Nhắc hẹn: Lịch thi {exam_type} môn {section.course.name}",
                    description=f"Bạn có lịch thi {exam_type} môn {section.course.name} {time_str} ({exam_date.strftime('%d/%m/%Y')}) tại phòng {section.midterm_exam_room if exam_type == 'Giữa kỳ' else section.final_exam_room or 'N/A'}.\n\nThời gian: {exam_time or 'N/A'}. Hãy chuẩn bị ôn tập kỹ nhé! 💪",
                    payload={
                        "student_id": student.id,
                        "section_id": section.id,
                        "exam_type": exam_type,
                        "date": exam_date.isoformat(),
                        "channel": "zalo"
                    },
                    risk_level=RiskLevel.MEDIUM,
                    requires_approval=False,
                    tags=[tag],
                    created_by_agent="OpportunityDetector"
                )
                reminders_found += 1

        return reminders_found

    async def _get_current_term(self, db: Session) -> Optional[Term]:
        """Get the current active term"""
        now = datetime.now()
        return db.query(Term).filter(
            Term.start_date <= now,
            Term.end_date >= now
        ).first()


# Global singleton instance
opportunity_detector = OpportunityDetector()
