"""
Playbook Library System
Định nghĩa các playbooks (kịch bản) chuẩn cho AI Agent xử lý các tình huống phổ biến
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum

from app.models.task import TaskType, TaskPriority


class PlaybookTrigger(str, Enum):
    """Các trigger event kích hoạt playbook"""
    USER_REQUEST = "user_request"
    SCHEDULED = "scheduled"
    EVENT_DRIVEN = "event_driven"
    THRESHOLD_EXCEEDED = "threshold_exceeded"
    DEADLINE_APPROACHING = "deadline_approaching"


@dataclass
class PlaybookStep:
    """Một bước trong playbook"""
    step_number: int
    action: str
    description: str
    tools_needed: List[str] = field(default_factory=list)
    expected_output: str = ""
    failure_handling: str = "escalate"
    requires_approval: bool = False
    parallel: bool = False  # Có thể chạy song song với bước khác


@dataclass
class Playbook:
    """
    Playbook - Kịch bản xử lý có sẵn cho tình huống phổ biến
    """
    id: str
    name: str
    description: str
    task_type: TaskType
    priority: TaskPriority
    triggers: List[PlaybookTrigger]
    
    # Điều kiện áp dụng
    conditions: Dict[str, Any] = field(default_factory=dict)
    
    # Các bước thực hiện
    steps: List[PlaybookStep] = field(default_factory=list)
    
    # Context cần thu thập
    required_context: List[str] = field(default_factory=list)
    
    # Expected outcomes
    success_criteria: List[str] = field(default_factory=list)
    
    # Follow-up
    follow_up_after_days: Optional[int] = None
    
    # Metadata
    estimated_duration_minutes: int = 30
    requires_human_approval: bool = False
    tags: List[str] = field(default_factory=list)


# ============================================================================
# ACADEMIC ADVISING PLAYBOOKS
# ============================================================================

PLAYBOOK_DANGKY_HOCPHAN_TOIUU = Playbook(
    id="DANGKY_HOCPHAN_TOIUU",
    name="Tư vấn đăng ký học phần tối ưu",
    description="Playbook tư vấn sinh viên đăng ký học phần kỳ tiếp theo một cách tối ưu",
    task_type=TaskType.TUVAN_DANGKY,
    priority=TaskPriority.HIGH,
    triggers=[PlaybookTrigger.USER_REQUEST, PlaybookTrigger.SCHEDULED],
    conditions={
        "registration_window": "open_or_upcoming",
        "student_status": "active"
    },
    required_context=[
        "student_transcript",
        "degree_progress",
        "available_courses",
        "prerequisites_status",
        "student_preferences"
    ],
    steps=[
        PlaybookStep(
            step_number=1,
            action="collect_context",
            description="Thu thập thông tin sinh viên và tiến độ học tập",
            tools_needed=["query_student_info", "query_student_grades", "degree_audit"],
            expected_output="Student context package với transcript và degree progress"
        ),
        PlaybookStep(
            step_number=2,
            action="degree_audit",
            description="Kiểm tra tiến độ CTĐT và xác định môn còn thiếu",
            tools_needed=["degree_audit.get_gap_analysis", "degree_audit.get_eligible_courses"],
            expected_output="Gap analysis với danh sách môn thiếu và môn có thể đăng ký"
        ),
        PlaybookStep(
            step_number=3,
            action="query_available_sections",
            description="Tìm lớp học phần còn chỗ trong kỳ tiếp theo",
            tools_needed=["query_available_courses"],
            expected_output="Danh sách lớp học phần khả dụng với lịch học và số chỗ"
        ),
        PlaybookStep(
            step_number=4,
            action="generate_registration_options",
            description="Sinh 2-3 phương án đăng ký khác nhau",
            tools_needed=["registration_planner.generate_options"],
            expected_output="3 phương án A/B/C với ưu nhược điểm từng phương án"
        ),
        PlaybookStep(
            step_number=5,
            action="schedule_optimization",
            description="Tối ưu hóa thời khóa biểu cho mỗi phương án",
            tools_needed=["registration_planner.optimize_schedule"],
            expected_output="TKB tối ưu, không trùng lịch, phân bổ đều"
        ),
        PlaybookStep(
            step_number=6,
            action="risk_assessment",
            description="Đánh giá rủi ro cho mỗi phương án",
            tools_needed=["calculate_gpa_prediction", "analyze_grade_trend"],
            expected_output="Risk assessment cho mỗi phương án"
        ),
        PlaybookStep(
            step_number=7,
            action="present_recommendations",
            description="Trình bày khuyến nghị cho sinh viên",
            expected_output="Báo cáo tư vấn với 3 phương án và khuyến nghị"
        ),
        PlaybookStep(
            step_number=8,
            action="create_draft",
            description="Tạo draft đăng ký nếu sinh viên chọn phương án",
            tools_needed=["create_registration_draft"],
            expected_output="Registration draft chờ xác nhận",
            requires_approval=True
        )
    ],
    success_criteria=[
        "Sinh viên hiểu rõ các phương án",
        "Phương án được chọn không vi phạm quy định",
        "Draft đăng ký được tạo (nếu chọn)"
    ],
    follow_up_after_days=7,
    estimated_duration_minutes=45,
    requires_human_approval=False,
    tags=["academic_advising", "registration", "high_priority"]
)


PLAYBOOK_CANHBAO_HOCVU = Playbook(
    id="CANHBAO_HOCVU",
    name="Cảnh báo học vụ và can thiệp",
    description="Phát hiện sinh viên có nguy cơ học vụ và đưa ra can thiệp phù hợp",
    task_type=TaskType.CANHBAO_HOCVU,
    priority=TaskPriority.CRITICAL,
    triggers=[PlaybookTrigger.THRESHOLD_EXCEEDED, PlaybookTrigger.SCHEDULED],
    conditions={
        "risk_level": ["HIGH", "CRITICAL"],
        "term_progress": "midterm_or_later"
    },
    required_context=[
        "student_grades",
        "attendance_records",
        "assignment_submissions",
        "gpa_trend"
    ],
    steps=[
        PlaybookStep(
            step_number=1,
            action="detect_risk_factors",
            description="Phát hiện các yếu tố rủi ro",
            tools_needed=["query_student_grades", "query_attendance", "analyze_grade_trend"],
            expected_output="Risk score và danh sách risk factors"
        ),
        PlaybookStep(
            step_number=2,
            action="calculate_risk_level",
            description="Tính toán mức độ rủi ro (LOW/MED/HIGH/CRITICAL)",
            tools_needed=["risk_detection.calculate_risk_score"],
            expected_output="Risk level classification"
        ),
        PlaybookStep(
            step_number=3,
            action="select_intervention",
            description="Chọn hình thức can thiệp phù hợp theo mức độ",
            expected_output="Intervention plan (nhắc nhẹ/kế hoạch/hẹn CVHT/bắt buộc gặp)"
        ),
        PlaybookStep(
            step_number=4,
            action="send_warning",
            description="Gửi cảnh báo cho sinh viên",
            tools_needed=["send_notification"],
            expected_output="Warning notification sent",
            requires_approval=True  # Cảnh báo nặng cần duyệt
        ),
        PlaybookStep(
            step_number=5,
            action="notify_advisor",
            description="Thông báo CVHT về sinh viên rủi ro cao",
            tools_needed=["send_notification"],
            expected_output="Advisor notified"
        ),
        PlaybookStep(
            step_number=6,
            action="create_improvement_plan",
            description="Tạo kế hoạch cải thiện cho sinh viên",
            expected_output="Action plan với checkpoints cụ thể"
        ),
        PlaybookStep(
            step_number=7,
            action="schedule_follow_up",
            description="Lên lịch theo dõi sau 7/14 ngày",
            tools_needed=["create_task"],
            expected_output="Follow-up task created"
        )
    ],
    success_criteria=[
        "Sinh viên nhận được cảnh báo",
        "CVHT được thông báo",
        "Kế hoạch cải thiện được tạo",
        "Follow-up được lên lịch"
    ],
    follow_up_after_days=7,
    estimated_duration_minutes=30,
    requires_human_approval=True,  # Cảnh báo học vụ cần duyệt
    tags=["early_warning", "intervention", "critical"]
)


PLAYBOOK_XU_LY_KHIEU_NAI_DIEM = Playbook(
    id="XU_LY_KHIEU_NAI_DIEM",
    name="Xử lý khiếu nại điểm",
    description="Hướng dẫn sinh viên quy trình khiếu nại điểm và theo dõi tiến độ",
    task_type=TaskType.XU_LY_KHIEU_NAI,
    priority=TaskPriority.HIGH,
    triggers=[PlaybookTrigger.USER_REQUEST],
    conditions={
        "complaint_type": "grade_dispute"
    },
    required_context=[
        "student_grade",
        "course_info",
        "grade_policy"
    ],
    steps=[
        PlaybookStep(
            step_number=1,
            action="verify_grade",
            description="Xác minh điểm sinh viên khiếu nại",
            tools_needed=["query_student_grades"],
            expected_output="Grade details và thành phần điểm"
        ),
        PlaybookStep(
            step_number=2,
            action="search_policy",
            description="Tìm quy định về khiếu nại điểm",
            tools_needed=["rag_search_documents"],
            expected_output="Policy về khiếu nại điểm với citations"
        ),
        PlaybookStep(
            step_number=3,
            action="check_deadline",
            description="Kiểm tra deadline khiếu nại",
            expected_output="Còn trong thời hạn hay không"
        ),
        PlaybookStep(
            step_number=4,
            action="explain_process",
            description="Giải thích quy trình khiếu nại",
            expected_output="Step-by-step guide cho sinh viên"
        ),
        PlaybookStep(
            step_number=5,
            action="create_ticket",
            description="Tạo ticket khiếu nại chính thức",
            tools_needed=["create_ticket"],
            expected_output="Ticket ID và timeline xử lý"
        ),
        PlaybookStep(
            step_number=6,
            action="notify_lecturer",
            description="Thông báo giảng viên về khiếu nại",
            tools_needed=["send_notification"],
            expected_output="Lecturer notified"
        )
    ],
    success_criteria=[
        "Sinh viên hiểu quy trình",
        "Ticket được tạo",
        "Giảng viên được thông báo"
    ],
    follow_up_after_days=5,
    estimated_duration_minutes=20,
    requires_human_approval=False,
    tags=["complaint_handling", "grade_dispute"]
)


PLAYBOOK_THONG_BAO_LOP_HANHCHINH = Playbook(
    id="THONG_BAO_LOP_HANHCHINH",
    name="Gửi thông báo lớp hành chính",
    description="Gửi thông báo đến toàn bộ hoặc một phần sinh viên lớp hành chính",
    task_type=TaskType.THONG_BAO_LOP,
    priority=TaskPriority.MEDIUM,
    triggers=[PlaybookTrigger.USER_REQUEST, PlaybookTrigger.SCHEDULED],
    conditions={
        "role": "advisor_or_class_monitor"
    },
    required_context=[
        "class_roster",
        "announcement_content"
    ],
    steps=[
        PlaybookStep(
            step_number=1,
            action="identify_audience",
            description="Xác định đối tượng nhận thông báo",
            expected_output="Filtered student list (all, risk group, incomplete registration, etc.)"
        ),
        PlaybookStep(
            step_number=2,
            action="validate_content",
            description="Kiểm tra nội dung thông báo",
            expected_output="Content validated (no sensitive info, proper format)"
        ),
        PlaybookStep(
            step_number=3,
            action="schedule_or_send",
            description="Gửi ngay hoặc lên lịch gửi",
            tools_needed=["send_notification"],
            expected_output="Notifications sent or scheduled"
        ),
        PlaybookStep(
            step_number=4,
            action="track_read_status",
            description="Theo dõi ai đã xem thông báo",
            expected_output="Read status tracking enabled"
        ),
        PlaybookStep(
            step_number=5,
            action="remind_unread",
            description="Nhắc lại người chưa đọc sau 24h",
            tools_needed=["send_notification"],
            expected_output="Reminders sent to unread users"
        )
    ],
    success_criteria=[
        "Thông báo gửi đến đúng đối tượng",
        "Tracking được kích hoạt",
        "Reminder được lên lịch"
    ],
    follow_up_after_days=3,
    estimated_duration_minutes=15,
    requires_human_approval=False,
    tags=["communication", "class_management"]
)


PLAYBOOK_NHAC_DEADLINE_BAITAP = Playbook(
    id="NHAC_DEADLINE_BAITAP",
    name="Nhắc deadline bài tập",
    description="Nhắc nhở sinh viên về deadline bài tập sắp đến hạn",
    task_type=TaskType.NHAC_DEADLINE,
    priority=TaskPriority.MEDIUM,
    triggers=[PlaybookTrigger.DEADLINE_APPROACHING, PlaybookTrigger.SCHEDULED],
    conditions={
        "days_until_deadline": "<=3"
    },
    required_context=[
        "assignment_info",
        "submission_status",
        "student_list"
    ],
    steps=[
        PlaybookStep(
            step_number=1,
            action="check_submissions",
            description="Kiểm tra ai đã nộp, ai chưa nộp",
            tools_needed=["query_lms_assignments"],
            expected_output="List of students who haven't submitted"
        ),
        PlaybookStep(
            step_number=2,
            action="personalize_reminder",
            description="Cá nhân hóa lời nhắc cho từng sinh viên",
            expected_output="Personalized reminder messages"
        ),
        PlaybookStep(
            step_number=3,
            action="send_reminders",
            description="Gửi nhắc nhở qua notification",
            tools_needed=["send_notification"],
            expected_output="Reminders sent to pending students"
        ),
        PlaybookStep(
            step_number=4,
            action="escalate_risk",
            description="Báo cáo sinh viên có nhiều bài chưa nộp",
            expected_output="Risk report for students with multiple missing assignments"
        )
    ],
    success_criteria=[
        "Nhắc nhở được gửi đến đúng người",
        "Sinh viên rủi ro được identify"
    ],
    estimated_duration_minutes=10,
    requires_human_approval=False,
    tags=["deadline", "assignment", "proactive"]
)


PLAYBOOK_HEN_GAP_CVHT = Playbook(
    id="HEN_GAP_CVHT",
    name="Đặt lịch gặp cố vấn học tập",
    description="Hỗ trợ sinh viên đặt lịch gặp CVHT",
    task_type=TaskType.HEN_GAP_CVHT,
    priority=TaskPriority.MEDIUM,
    triggers=[PlaybookTrigger.USER_REQUEST],
    required_context=[
        "student_info",
        "advisor_schedule",
        "meeting_reason"
    ],
    steps=[
        PlaybookStep(
            step_number=1,
            action="identify_advisor",
            description="Xác định CVHT của sinh viên",
            tools_needed=["query_student_info"],
            expected_output="Advisor information"
        ),
        PlaybookStep(
            step_number=2,
            action="check_availability",
            description="Kiểm tra lịch trống của CVHT",
            tools_needed=["query_advisor_schedule"],
            expected_output="Available time slots"
        ),
        PlaybookStep(
            step_number=3,
            action="propose_times",
            description="Đề xuất 3-4 khung giờ phù hợp",
            expected_output="Time slot proposals"
        ),
        PlaybookStep(
            step_number=4,
            action="create_appointment",
            description="Tạo lịch hẹn sau khi sinh viên chọn",
            tools_needed=["create_calendar_event"],
            expected_output="Appointment created"
        ),
        PlaybookStep(
            step_number=5,
            action="send_confirmations",
            description="Gửi xác nhận cho cả sinh viên và CVHT",
            tools_needed=["send_notification"],
            expected_output="Both parties notified"
        ),
        PlaybookStep(
            step_number=6,
            action="send_reminder",
            description="Nhắc lịch trước 1 ngày",
            tools_needed=["send_notification"],
            expected_output="Reminders scheduled"
        )
    ],
    success_criteria=[
        "Lịch hẹn được tạo thành công",
        "Cả hai bên nhận được xác nhận"
    ],
    estimated_duration_minutes=10,
    requires_human_approval=False,
    tags=["appointment", "advisor_meeting"]
)


# ============================================================================
# PLAYBOOK REGISTRY
# ============================================================================

PLAYBOOK_REGISTRY: Dict[str, Playbook] = {
    "DANGKY_HOCPHAN_TOIUU": PLAYBOOK_DANGKY_HOCPHAN_TOIUU,
    "CANHBAO_HOCVU": PLAYBOOK_CANHBAO_HOCVU,
    "XU_LY_KHIEU_NAI_DIEM": PLAYBOOK_XU_LY_KHIEU_NAI_DIEM,
    "THONG_BAO_LOP_HANHCHINH": PLAYBOOK_THONG_BAO_LOP_HANHCHINH,
    "NHAC_DEADLINE_BAITAP": PLAYBOOK_NHAC_DEADLINE_BAITAP,
    "HEN_GAP_CVHT": PLAYBOOK_HEN_GAP_CVHT,
}


def get_playbook(playbook_id: str) -> Optional[Playbook]:
    """Get playbook by ID"""
    return PLAYBOOK_REGISTRY.get(playbook_id)


def select_playbook(
    task_type: TaskType,
    context: Dict[str, Any] = None
) -> Optional[Playbook]:
    """
    Select appropriate playbook based on task type and context
    
    Args:
        task_type: Type of task
        context: Additional context for selection
        
    Returns:
        Best matching playbook or None
    """
    context = context or {}
    
    # Find playbooks matching task type
    candidates = [
        pb for pb in PLAYBOOK_REGISTRY.values()
        if pb.task_type == task_type
    ]
    
    if not candidates:
        return None
    
    # If only one candidate, return it
    if len(candidates) == 1:
        return candidates[0]
    
    # TODO: More sophisticated selection based on context conditions
    # For now, return first match
    return candidates[0]


def list_playbooks(task_type: TaskType = None) -> List[Playbook]:
    """List all playbooks, optionally filtered by task type"""
    playbooks = list(PLAYBOOK_REGISTRY.values())
    
    if task_type:
        playbooks = [pb for pb in playbooks if pb.task_type == task_type]
    
    return playbooks
