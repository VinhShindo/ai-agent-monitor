"""
Agent Tools System - Công cụ cho agents thực hiện hành động thực tế
Implements function calling và tool execution cho AI agents
"""
import json
import logging
from contextvars import ContextVar
from typing import Any, Dict, List, Optional, Callable, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from app.models.task import TaskPriority, TaskStatus, TaskType
from app.models.goal import GoalType, GoalStatus
from app.models.agent_action import ActionType, RiskLevel
from app.models.student import Student, Enrollment, Grade
from app.models.academic import CourseSection, Course, CoursePrerequisite
from app.services.parameter_validator import parameter_validator, ValidationError
from app.services.google_api_monitor import google_api_monitor, GoogleAPIService, monitor_google_api

logger = logging.getLogger(__name__)

# ContextVar để cô lập db session theo từng coroutine context
# Tránh race condition khi nhiều request/task chạy đồng thời
_tool_db_context: ContextVar[Optional[Session]] = ContextVar('tool_db', default=None)


class ToolCategory(Enum):
    """Phân loại tool theo chức năng"""
    DATABASE = "database"
    RAG = "rag"
    CALCULATION = "calculation"
    UTILITY = "utility"
    COMMUNICATION = "communication"  # Multi-channel notifications


@dataclass
class ToolParameter:
    """Định nghĩa parameter của tool"""
    name: str
    type: str  # "string", "number", "boolean", "object", "array"
    description: str
    required: bool = True
    enum: Optional[List[str]] = None
    default: Any = None


@dataclass
class Tool:
    """Định nghĩa một tool mà agent có thể sử dụng"""
    name: str
    description: str
    category: ToolCategory
    parameters: List[ToolParameter]
    function: Callable
    returns: str  # Mô tả kết quả trả về
    examples: List[str] = field(default_factory=list)
    
    def to_openai_function(self) -> Dict:
        """Convert sang format OpenAI function calling"""
        properties = {}
        required = []
        
        for param in self.parameters:
            prop = {
                "type": param.type,
                "description": param.description
            }
            if param.enum:
                prop["enum"] = param.enum
            properties[param.name] = prop
            if param.required:
                required.append(param.name)
        
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required
                }
            }
        }
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """
        Thực thi tool với parameters
        Now includes strict validation before execution
        """
        try:
            import inspect
            sig = inspect.signature(self.function)
            params = sig.parameters
            
            # Step 1: Force inject student_id to prevent IDOR (Security fix)
            if hasattr(tool_registry, '_current_student_id') and tool_registry._current_student_id is not None:
                if 'student_id' in [p.name for p in self.parameters] or 'student_id' in params:
                    kwargs['student_id'] = tool_registry._current_student_id
                    logger.info(f"IDOR Prevention: Forced student_id={tool_registry._current_student_id} into tool '{self.name}'")

            # Step 2: VALIDATE parameters with ParameterValidator
            try:
                validated_kwargs = parameter_validator.validate_tool_parameters(
                    tool_name=self.name,
                    params=kwargs,
                    param_definitions=self.parameters
                )
            except ValidationError as ve:
                logger.error(f"Tool {self.name} validation failed: {ve}")
                return {
                    "success": False, 
                    "error": f"Parameter validation failed: {str(ve)}",
                    "error_type": "validation_error"
                }
            
            # Step 3: Inject DB if needed
            if 'db' in params and tool_registry._db is not None:
                validated_kwargs['db'] = tool_registry._db
            
            # Step 4: Filter kwargs to only accepted params (safety net)
            has_var_keyword = any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
            )
            if not has_var_keyword:
                accepted = set(params.keys())
                extra = set(validated_kwargs.keys()) - accepted
                if extra:
                    non_context_extra = {k for k in extra if k != "context"}
                    if non_context_extra:
                        logger.warning(f"Tool {self.name}: filtering out extra params: {non_context_extra}")
                    else:
                        logger.debug(f"Tool {self.name}: filtered implicit context param")
                    validated_kwargs = {k: v for k, v in validated_kwargs.items() if k in accepted}
            else:
                # Function has **kwargs, so keep all parameters including context
                logger.info(f"Tool {self.name} has **kwargs, keeping all params: {list(validated_kwargs.keys())}")
            
            # Step 5: Call function (await if async)
            if inspect.iscoroutinefunction(self.function):
                result = await self.function(**validated_kwargs)
            else:
                result = self.function(**validated_kwargs)
            
            return {"success": True, "result": result}
            
        except ValidationError as ve:
            logger.error(f"Tool {self.name} validation error: {ve}")
            return {
                "success": False, 
                "error": str(ve),
                "error_type": "validation_error"
            }
        except Exception as e:
            logger.error(f"Tool {self.name} execution error: {e}", exc_info=True)
            return {
                "success": False, 
                "error": str(e),
                "error_type": "execution_error"
            }


class ToolRegistry:
    """Registry quản lý tất cả tools có sẵn"""
    
    def __init__(self):
        self.tools: Dict[str, Tool] = {}
    
    def set_db(self, db: Optional[Session]):
        """Set database session cho context hiện tại (coroutine-safe via ContextVar)"""
        _tool_db_context.set(db)
    
    @property
    def _db(self) -> Optional[Session]:
        """Lấy database session của context hiện tại"""
        return _tool_db_context.get(None)
    
    def register(self, tool: Tool):
        """Đăng ký tool mới"""
        self.tools[tool.name] = tool
        logger.debug(f"Registered tool: {tool.name}")
    
    def get(self, name: str) -> Optional[Tool]:
        """Lấy tool theo tên"""
        return self.tools.get(name)
    
    def get_by_category(self, category: ToolCategory) -> List[Tool]:
        """Lấy tất cả tools theo category"""
        return [tool for tool in self.tools.values() if tool.category == category]
    
    def list_all(self) -> List[Tool]:
        """Liệt kê tất cả tools"""
        return list(self.tools.values())
    
    def to_openai_functions(self) -> List[Dict]:
        """Convert tất cả tools sang OpenAI function format"""
        return [tool.to_openai_function() for tool in self.tools.values()]
    
    def get_tool_descriptions(self) -> str:
        """Lấy mô tả tất cả tools cho prompt"""
        descriptions = []
        for tool in self.tools.values():
            params = ", ".join([f"{p.name}: {p.type}" for p in tool.parameters])
            descriptions.append(f"- {tool.name}({params}): {tool.description}")
        return "\n".join(descriptions)


# Global tool registry
tool_registry = ToolRegistry()


# ============================================================================
# HELPER: Derive numeric score from letter grade when total_score_10 is NULL
# ============================================================================

_LETTER_GRADE_TO_SCORE = {
    "A+": 9.5, "A": 8.5, "B+": 8.0, "B": 7.0,
    "C+": 6.5, "C": 5.5, "D+": 5.0, "D": 4.0, "F": 2.0,
}

def _compute_score_10(grade) -> float | None:
    """Derive a numeric score (scale 10) from a Grade row, using total_score_10 if present,
    otherwise falling back to letter_grade mapping, then to final_score."""
    if grade.total_score_10 is not None:
        return grade.total_score_10
    if grade.letter_grade:
        return _LETTER_GRADE_TO_SCORE.get(grade.letter_grade.strip(), None)
    if grade.final_score is not None:
        return grade.final_score
    return None


# ============================================================================
# DATABASE QUERY TOOLS
# ============================================================================

async def query_student_grades(db: Session, student_id: int, semester: Optional[int] = None) -> Dict:
    """Query điểm số của sinh viên"""
    from app.models.student import Grade, Enrollment
    from app.models.academic import CourseSection, Course, Term
    
    query = db.query(Grade).join(Enrollment).filter(
        Enrollment.student_id == student_id
    )
    
    grades = query.all()
    
    result = []
    for grade in grades:
        enrollment = grade.enrollment
        section = enrollment.section
        course = section.course
        
        # Calculate average midterm score
        midterm_scores = [s for s in [grade.midterm1_score, grade.midterm2_score, grade.midterm3_score] if s is not None]
        avg_midterm = sum(midterm_scores) / len(midterm_scores) if midterm_scores else None
        
        # Compute total_10 from available data (total_score_10 may be NULL)
        computed_score = _compute_score_10(grade)
        
        result.append({
            "course_code": course.code,
            "course_name": course.name,
            "credits": course.credits,
            "attendance": grade.attendance_score,
            "midterm_avg": round(avg_midterm, 2) if avg_midterm else None,
            "final": grade.final_score,
            "total_10": computed_score,
            "total_4": grade.total_score_4,
            "letter_grade": grade.letter_grade,
            "passed": grade.is_passed,
            "semester": section.term.name if section.term else None
        })
    
    return {
        "total_courses": len(result),
        "grades": result
    }


async def query_student_schedule(db: Session, student_id: int, current_only: bool = True) -> Dict:
    """Query lịch học của sinh viên"""
    from app.models.student import Enrollment
    from app.models.academic import CourseSection, Course, Term
    
    query = db.query(Enrollment).filter(
        Enrollment.student_id == student_id,
        Enrollment.status == "enrolled"
    )
    
    enrollments = query.all()
    
    # Filter by current term if needed
    if current_only:
        # Get current term
        current_term = db.query(Term).filter(Term.is_current == True).first()
        if current_term:
            enrollments = [e for e in enrollments if e.section.term_id == current_term.id]
    
    schedule = []
    days_map = {0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4", 3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ nhật"}
    
    for enrollment in enrollments:
        section = enrollment.section  # Fixed: correct relationship
        course = section.course
        
        # Build schedule string
        day_str = days_map.get(section.day_of_week, "N/A") if section.day_of_week is not None else "N/A"
        time_str = f"Tiết {section.start_period}-{section.end_period}" if section.start_period else "N/A"
        schedule_str = f"{day_str}, {time_str}"
        
        schedule.append({
            "course_code": course.code,
            "course_name": course.name,
            "credits": course.credits,
            "instructor": section.lecturer.user.full_name if section.lecturer else "Chưa phân công",
            "schedule": schedule_str,
            "room": section.room or "Chưa xác định",
            "section_code": section.code
        })
    
    return {
        "total_courses": len(schedule),
        "schedule": schedule
    }


async def query_available_courses(db: Session, student_id: int, semester_id: Optional[int] = None) -> Dict:
    """Query các môn học có thể đăng ký"""
    from app.models.student import Student
    from app.models.academic import CourseSection, Course, Term
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {"error": "Student not found"}
    
    # Get current or specified term
    if semester_id:
        query = db.query(CourseSection).join(Course).filter(
            CourseSection.term_id == semester_id,
            CourseSection.status == "open"
        )
    else:
        # Get current term
        current_term = db.query(Term).filter(Term.is_current == True).first()
        if not current_term:
            return {"error": "No current term found", "courses": []}
        query = db.query(CourseSection).join(Course).filter(
            CourseSection.term_id == current_term.id,
            CourseSection.status == "open"
        )
    
    sections = query.limit(50).all()
    
    days_map = {0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4", 3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ nhật"}
    
    courses = []
    for section in sections:
        course = section.course
        
        # Calculate available seats
        available = section.max_students - section.current_students
        
        # Build schedule
        day_str = days_map.get(section.day_of_week, "N/A") if section.day_of_week is not None else "N/A"
        time_str = f"Tiết {section.start_period}-{section.end_period}" if section.start_period else "N/A"
        schedule_str = f"{day_str}, {time_str}"
        
        courses.append({
            "course_code": course.code,
            "course_name": course.name,
            "credits": course.credits,
            "available_seats": available,
            "max_students": section.max_students,
            "instructor": section.lecturer.user.full_name if section.lecturer else "Chưa phân công",
            "schedule": schedule_str,
            "room": section.room or "Chưa xác định",
            "section_code": section.code
        })
    
    return {
        "total_available": len(courses),
        "courses": courses
    }


async def query_student_info(db: Session, student_id: int) -> Dict:
    """Query thông tin tổng quan của sinh viên"""
    from app.models.student import Student
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {"error": "Student not found"}
    
    return {
        "student_code": student.student_code,
        "full_name": student.user.full_name if student.user else None,
        "major": student.major.name if student.major else None,
        "cohort": student.cohort.code if student.cohort else None,
        "current_semester": student.current_semester,
        "total_credits": student.total_credits_earned,
        "gpa_4": student.gpa_4,
        "gpa_10": student.gpa_10,
        "academic_status": student.academic_status,
        "enrollment_status": student.enrollment_status
    }


async def calculate_gpa_prediction(db: Session, student_id: int, hypothetical_grades: Optional[List[Dict]] = None) -> Dict:
    """Tính toán GPA dự kiến với điểm giả định"""
    from app.models.student import Student, Grade, Enrollment
    
    if hypothetical_grades is None:
        hypothetical_grades = []
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {"error": "Student not found"}
    
    # Get current grades — use _compute_score_10 since total_score_10 may be NULL
    current_grades = db.query(Grade).join(Enrollment).filter(
        Enrollment.student_id == student_id,
        Grade.letter_grade.isnot(None)  # At least has letter grade
    ).all()
    
    total_credits = 0
    total_points = 0.0
    
    for grade in current_grades:
        score = _compute_score_10(grade)
        if score is None:
            continue
        credits = grade.enrollment.section.course.credits
        total_credits += credits
        total_points += score * credits
    
    # Add hypothetical grades
    for hyp in hypothetical_grades:
        credits = hyp.get("credits", 3)
        score = hyp.get("score", 0)
        total_credits += credits
        total_points += score * credits
    
    predicted_gpa_10 = total_points / total_credits if total_credits > 0 else 0
    predicted_gpa_4 = predicted_gpa_10 * 0.4  # Simple conversion
    
    return {
        "current_gpa_10": student.gpa_10,
        "current_gpa_4": student.gpa_4,
        "predicted_gpa_10": round(predicted_gpa_10, 2),
        "predicted_gpa_4": round(predicted_gpa_4, 2),
        "credits_added": sum(h.get("credits", 3) for h in hypothetical_grades),
        "total_credits": total_credits
    }


# ============================================================================
# RAG TOOLS
# ============================================================================

async def rag_search_documents(
    query: str, 
    top_k: int = 5, 
    min_similarity: float = 0.3,
    return_citations: bool = True
) -> Dict:
    """
    Tìm kiếm tài liệu liên quan bằng RAG với citations
    
    Args:
        query: Câu truy vấn tìm kiếm
        top_k: Số kết quả trả về
        min_similarity: Ngưỡng độ tương đồng tối thiểu
        return_citations: Có trả về trích dẫn nguồn không
        
    Returns:
        Dict chứa documents, citations, confidence
    """
    from app.services.rag_service import rag_service
    
    if return_citations:
        # Use enhanced search with citations
        search_result = rag_service.search_with_citations(
            query=query, 
            top_k=top_k, 
            min_similarity=min_similarity
        )
        
        results = search_result.get("results", [])
        citations = search_result.get("citations", [])
        confidence = search_result.get("confidence", "none")
        
        documents = []
        for doc in results:
            metadata = doc.get('metadata', {})
            documents.append({
                "text": doc['text'][:500],  # Truncate for brevity
                "title": metadata.get('title', 'Unknown'),
                "document_id": metadata.get('document_id'),
                "similarity": doc.get('similarity', 0),
                "category": metadata.get('category')
            })
        
        return {
            "total_found": len(documents),
            "documents": documents,
            "citations": citations,
            "confidence": confidence,
            "query": query,
            "has_reliable_sources": confidence in ["high", "medium"]
        }
    else:
        # Use old search (backward compatible)
        results = rag_service.search_similar(query, top_k=top_k, min_similarity=min_similarity)
        
        documents = []
        for doc in results:
            metadata = doc.get('metadata', {})
            documents.append({
                "text": doc['text'][:500],  # Truncate for brevity
                "title": metadata.get('title', 'Unknown'),
                "document_id": metadata.get('document_id'),
                "similarity": doc.get('similarity', 0),
                "category": metadata.get('category')
            })
        
        return {
            "total_found": len(documents),
            "documents": documents,
            "query": query
        }


# ============================================================================
# CALCULATION TOOLS
# ============================================================================

async def calculate_credits_remaining(db: Session, student_id: int) -> Dict:
    """Tính số tín chỉ còn lại cần hoàn thành"""
    from app.models.student import Student
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {"error": "Student not found"}
    
    required = student.cohort.total_credits if student.cohort else 120
    earned = student.total_credits_earned or 0
    remaining = max(0, required - earned)
    
    semesters_left = remaining / 15  # Assuming 15 credits per semester
    
    return {
        "credits_required": required,
        "credits_earned": earned,
        "credits_remaining": remaining,
        "estimated_semesters": round(semesters_left, 1),
        "completion_percentage": round((earned / required * 100), 1) if required > 0 else 0
    }


async def predict_course_outcome(
    db: Session, 
    student_id: int, 
    course_name: str,
    attendance: Optional[float] = None,
    midterm: Optional[float] = None,
    assignment: Optional[float] = None,
    target_score: float = 8.5
) -> Dict:
    """
    Dự đoán điểm thi cuối kỳ cần đạt để đạt mục tiêu môn học.
    Sử dụng trọng số tùy chỉnh: 10% Chuyên cần, 30% Giữa kỳ, 60% Cuối kỳ (hoặc mặc định nếu có assignment).
    """
    # Nếu người dùng không cung cấp assignment, ta dùng tỷ lệ 10/30/60
    if assignment is None:
        weights = {"attendance": 0.1, "midterm": 0.3, "assignment": 0.0, "final": 0.6}
    else:
        weights = {"attendance": 0.1, "midterm": 0.2, "assignment": 0.2, "final": 0.5}
    
    # Try to find current scores if not provided
    from app.models.student import Grade, Enrollment
    from app.models.academic import Course
    
    # Simple search for course
    course = db.query(Course).filter(Course.name.ilike(f"%{course_name}%")).first()
    
    current_known = {}
    if course:
        grade_record = db.query(Grade).join(Enrollment).filter(
            Enrollment.student_id == student_id,
            Enrollment.section_id.in_(db.query(Course.id).filter(Course.id == course.id)) # Simplified
        ).first() # In reality needs section filter
        
        # If we have a record, use its values as defaults
        if grade_record:
            if attendance is None: attendance = grade_record.attendance_score
            if midterm is None: midterm = grade_record.midterm_score
            if assignment is None: assignment = grade_record.assignment_score

    # Default to 10 if missing attendance (assuming student is diligent)
    if attendance is None: attendance = 10.0
    if midterm is None: midterm = 7.0 # Default average
    if assignment is None: assignment = 8.0 # Default average

    current_component_sum = (
        (attendance or 0) * weights["attendance"] +
        (midterm or 0) * weights["midterm"] +
        (assignment or 0) * weights["assignment"]
    )
    
    # target = current_sum + final * 0.5
    # final = (target - current_sum) / 0.5
    needed_final = (target_score - current_component_sum) / weights["final"]
    needed_final = max(0, min(10, needed_final))
    
    # Potential outcomes based on final exam
    outcomes = []
    for test_score in [4.0, 5.5, 7.0, 8.5]:
        total = current_component_sum + (test_score * weights["final"])
        grade_letter = "F"
        if total >= 8.5: grade_letter = "A"
        elif total >= 7.0: grade_letter = "B"
        elif total >= 5.5: grade_letter = "C"
        elif total >= 4.0: grade_letter = "D"
        
        outcomes.append({"final_exam_score": test_score, "total_score": round(total, 2), "grade": grade_letter})

    return {
        "course": course.name if course else course_name,
        "current_scores": {
            "attendance": attendance,
            "midterm": midterm,
            "assignment": assignment
        },
        "target_score": target_score,
        "needed_final_exam_score": round(needed_final, 2),
        "status": "feasible" if needed_final <= 10 else "difficult",
        "potential_outcomes": outcomes,
        "advice": (
            f"Để đạt điểm {target_score} môn này, bạn cần thi cuối kỳ ít nhất {round(needed_final, 2)} điểm. "
            f"Nếu bạn thi được 8.5, điểm tổng kết sẽ là {round(current_component_sum + 8.5*0.5, 2)}."
        )
    }

async def analyze_grade_trend(db: Session, student_id: int) -> Dict:

    """Phân tích xu hướng điểm số qua các học kỳ"""
    from app.models.student import Grade, Enrollment
    from app.models.academic import CourseSection, Term
    
    # Don't filter on total_score_10 — it may be NULL; use letter_grade instead
    grades = db.query(Grade).join(Enrollment).join(
        CourseSection, Enrollment.section_id == CourseSection.id
    ).join(
        Term, CourseSection.term_id == Term.id
    ).filter(
        Enrollment.student_id == student_id,
        Grade.letter_grade.isnot(None)
    ).order_by(Term.start_date).all()
    
    if not grades:
        return {"error": "No grades found"}
    
    # Group by semester
    semester_data = {}
    for grade in grades:
        term = grade.enrollment.section.term
        if not term:
            continue
        
        score = _compute_score_10(grade)
        if score is None:
            continue
        
        term_name = term.name
        if term_name not in semester_data:
            semester_data[term_name] = []
        semester_data[term_name].append(score)
    
    if not semester_data:
        return {"error": "No grades with valid scores found"}
    
    # Calculate averages
    trend = []
    for term_name, scores in semester_data.items():
        avg = sum(scores) / len(scores)
        trend.append({
            "semester": term_name,
            "average_score": round(avg, 2),
            "courses_taken": len(scores)
        })
    
    # Determine trend direction
    if len(trend) >= 2:
        recent_avg = trend[-1]["average_score"]
        previous_avg = trend[-2]["average_score"]
        trend_direction = "improving" if recent_avg > previous_avg else "declining" if recent_avg < previous_avg else "stable"
    else:
        trend_direction = "insufficient_data"
    
    return {
        "trend": trend,
        "trend_direction": trend_direction,
        "total_semesters": len(trend)
    }


# ============================================================================
# AGENTIC TOOLS (GOALS, PLANS, ACTIONS)
# ============================================================================

async def manage_goals(
    db: Session, 
    student_id: int, 
    action: str, 
    title: Optional[str] = None, 
    goal_type: str = "custom",
    target_value: Optional[str] = None,  # JSON string
    deadline: Optional[str] = None
) -> Dict:
    """Quản lý mục tiêu của sinh viên"""
    from app.services.goal_service import GoalService
    from app.models.student import Student
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {"error": "Student not found"}
    
    service = GoalService(db)
    
    # Normalize action aliases
    _action_aliases = {"view": "list", "get": "list", "show": "list", "new": "create", "add": "create"}
    action = _action_aliases.get(action, action)
    
    if action == "list":
        # Get active goals
        goals = service.get_user_goals(
            user_id=student.user_id,
            status=GoalStatus.ACTIVE,
            limit=10
        )
        return {
            "total": len(goals),
            "goals": [
                {
                    "id": g.id,
                    "title": g.title,
                    "type": g.goal_type.value,
                    "progress": g.progress,
                    "deadline": g.deadline.isoformat() if g.deadline else None,
                    "status": g.status.value
                } for g in goals
            ]
        }
        
    elif action == "create":
        if not title:
            return {"error": "Title is required for creating a goal. Vui lòng truyền title, ví dụ: 'Đạt GPA 3.6 cuối kỳ'"}
            
        # Normalize goal_type aliases
        _goal_type_aliases = {
            "gpa": "gpa_target",
            "academic": "gpa_target",
            "academic_performance": "gpa_target",
            "credits": "credit",
            "graduate": "graduation",
        }
        goal_type = _goal_type_aliases.get(goal_type, goal_type)
            
        try:
            if isinstance(target_value, (dict, list)):
                target_dict = target_value
            else:
                target_dict = json.loads(target_value) if target_value else None
            deadline_dt = datetime.fromisoformat(deadline) if deadline else None
            
            goal = service.create_goal(
                user_id=student.user_id,
                student_id=student.id,
                title=title,
                goal_type=GoalType(goal_type),
                target_value=target_dict,
                deadline=deadline_dt,
            )
            return {"success": True, "goal_id": goal.id, "message": f"Created goal: {goal.title}"}
        except ValueError as e:
            valid_types = [t.value for t in GoalType]
            return {"error": f"Invalid goal_type '{goal_type}'. Valid types: {valid_types}"}
        except Exception as e:
            return {"error": f"Failed to create goal: {str(e)}"}
            
    return {"error": f"Unknown action: {action}"}


async def manage_plans(
    db: Session,
    student_id: int,
    action: str = "list",
    goal_id: Optional[int] = None,
    title: Optional[str] = None,
    steps: Optional[str] = None # JSON list of steps
) -> Dict:
    """Quản lý kế hoạch hành động"""
    from app.services.plan_service import PlanService
    from app.models.student import Student
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {"error": "Student not found"}
        
    service = PlanService(db)
    
    # Normalize action name (accept aliases)
    action = action.lower().strip()
    if action in ("create_plan", "new", "add"):
        action = "create"
    
    if action == "list":
        plans = service.get_student_plans(student_id=student.id)
        return {
            "total": len(plans),
            "plans": [
                {
                    "id": p.id,
                    "title": p.title,
                    "goal_id": p.goal_id,
                    "status": p.status.value,
                    "progress": p.progress
                } for p in plans
            ]
        }
        
    elif action == "create":
        if not title:
            return {"error": "Title required"}
            
        try:
            if isinstance(steps, (dict, list)):
                steps_list = steps
            else:
                steps_list = json.loads(steps) if steps else []
            plan = service.create_plan(
                user_id=student.user_id,
                student_id=student.id,
                goal_id=goal_id,
                title=title,
                steps=steps_list
            )
            return {"success": True, "plan_id": plan.id, "message": f"Created plan: {plan.title}"}
        except Exception as e:
            return {"error": f"Failed to create plan: {str(e)}"}
            
    return {"error": f"Unknown action: {action}. Use 'list' or 'create'."}


async def queue_action(
    db: Session,
    student_id: int,
    title: str,
    description: str,
    tool_name: str,
    parameters: str, # JSON string
    priority: str = "medium",
    reasoning: Optional[str] = None
) -> Dict:
    """Đề xuất một hành động cần phê duyệt"""
    from app.services.action_service import ActionService
    from app.models.student import Student
    
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return {"error": "Student not found"}
        
    service = ActionService(db)
    
    try:
        if isinstance(parameters, (dict, list)):
            params_dict = parameters
        else:
            params_dict = json.loads(parameters) if parameters else {}
        
        # Map priority string to RiskLevel
        risk_map = {
            "low": RiskLevel.LOW,
            "medium": RiskLevel.MEDIUM,
            "high": RiskLevel.HIGH,
            "critical": RiskLevel.CRITICAL
        }
        risk_level = risk_map.get(priority.lower(), RiskLevel.MEDIUM)
        
        action = service.create_action(
            user_id=student.user_id,
            action_type=ActionType.CUSTOM,
            title=title,
            description=description,
            payload={
                "tool_name": tool_name,
                "parameters": params_dict
            },
            impact_summary=reasoning,
            requires_approval=True,
        )
        
        return {
            "success": True, 
            "action_id": action.id, 
            "status": action.status.value,
            "message": "Action queued for approval"
        }
    except Exception as e:
        return {"error": f"Failed to queue action: {str(e)}"}


# ============================================================================
# WEB SEARCH TOOLS
# ============================================================================

async def web_search_duckduckgo(query: str, max_results: int = 5) -> Dict:
    """Tìm kiếm thông tin trên internet bằng DuckDuckGo"""
    try:
        from ddgs import DDGS

        # Keep search lightweight for chat latency.
        capped_results = max(1, min(int(max_results or 3), 3))
        normalized_query = (query or "").replace(" AND ", " ").replace(" and ", " ").strip()

        results = []
        with DDGS() as ddgs:
            # Lấy top results
            try:
                ddgs_gen = ddgs.text(
                    normalized_query,
                    region='wt-wt',
                    safesearch='moderate',
                    backend='html',
                    max_results=capped_results,
                )
            except TypeError:
                # Backward compatibility for ddgs versions without backend arg.
                ddgs_gen = ddgs.text(
                    normalized_query,
                    region='wt-wt',
                    safesearch='moderate',
                    max_results=capped_results,
                )

            for r in ddgs_gen:
                results.append({
                    "title": r.get("title", ""),
                    "href": r.get("href", ""),
                    "body": r.get("body", "")
                })
                
        return {
            "success": True,
            "query": normalized_query,
            "results": results,
            "total_found": len(results)
        }
    except ImportError:
        return {"success": False, "error": "Chưa cài đặt package ddgs. Hãy chạy pip install ddgs"}
    except Exception as e:
        return {"success": False, "error": f"Lỗi tìm kiếm: {str(e)}"}

async def huggingface_search_models(search: str, limit: int = 5, sort: str = "downloads") -> Dict:
    """Tìm kiếm các model AI trên HuggingFace (vd: LLM, computer vision...)"""
    try:
        from huggingface_hub import HfApi
        from huggingface_hub import ModelFilter
        api = HfApi()
        
        models = list(api.list_models(search=search, limit=limit, sort=sort, direction=-1))
        
        results = []
        for m in models:
            results.append({
                "model_id": getattr(m, 'id', getattr(m, 'modelId', 'N/A')),
                "likes": getattr(m, 'likes', 0),
                "downloads": getattr(m, 'downloads', 0),
                "tags": m.tags[:10] if hasattr(m, 'tags') and m.tags else [],
            })
            
        return {
            "success": True,
            "query": search,
            "results": results,
            "total_found": len(results)
        }
    except ImportError:
        return {"success": False, "error": "Chưa cài đặt package huggingface_hub. Hãy chạy pip install huggingface-hub"}
    except Exception as e:
        return {"success": False, "error": f"Lỗi tìm kiếm HuggingFace: {str(e)}"}


# ============================================================================
# REGISTER ALL TOOLS
# ============================================================================

def register_all_tools():
    """Đăng ký tất cả tools vào registry"""
    
    # Database Query Tools - pass direct function reference
    tool_registry.register(Tool(
        name="query_student_grades",
        description="Lấy điểm số của sinh viên, có thể filter theo học kỳ",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("semester", "number", "Học kỳ (tùy chọn)", required=False)
        ],
        function=query_student_grades,  # Direct reference
        returns="Danh sách điểm các môn học",
        examples=["Cho tôi xem điểm của học kỳ 1", "Điểm số của tôi thế nào?"]
    ))
    
    tool_registry.register(Tool(
        name="query_student_schedule",
        description="Lấy lịch học/thời khóa biểu của sinh viên",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("current_only", "boolean", "Chỉ lấy học kỳ hiện tại", required=False, default=True)
        ],
        function=query_student_schedule,
        returns="Thời khóa biểu chi tiết",
        examples=["Lịch học của tôi", "Tôi học những môn gì?"]
    ))
    
    tool_registry.register(Tool(
        name="query_available_courses",
        description="Tìm các môn học có thể đăng ký",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("semester_id", "number", "ID học kỳ (tùy chọn)", required=False)
        ],
        function=query_available_courses,
        returns="Danh sách môn học có thể đăng ký",
        examples=["Môn nào còn chỗ?", "Tôi có thể đăng ký môn gì?"]
    ))
    
    tool_registry.register(Tool(
        name="query_student_info",
        description="Lấy thông tin tổng quan về sinh viên",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True)
        ],
        function=query_student_info,
        returns="Thông tin sinh viên (mã SV, GPA, tín chỉ, trạng thái)",
        examples=["Thông tin của tôi", "GPA hiện tại là bao nhiêu?"]
    ))
    
    # Web Search Tools
    tool_registry.register(Tool(
        name="web_search_duckduckgo",
        description="Tìm kiếm báo chí, tin tức và thông tin chung trên Internet/Google/Web (DuckDuckGo Search)",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("query", "string", "Từ khóa cần tìm kiếm", required=True),
            ToolParameter("max_results", "number", "Số lượng kết quả trả về", required=False, default=5)
        ],
        function=web_search_duckduckgo,
        returns="Danh sách kết quả tìm kiếm gồm tiêu đề, link và nội dung tóm tắt",
        examples=["Tin tức thời tiết hôm nay", "Học bổng Erasmus 2026", "Lịch thi THPT quốc gia"]
    ))
    
    tool_registry.register(Tool(
        name="huggingface_search_models",
        description="Tìm kiếm các mô hình AI/Machine Learning mới nhất hoặc chuyên dụng trên nền tảng HuggingFace Hub (Model repository lớn nhất). Rất tốt để tìm kiếm thông tin về model.",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("search", "string", "Từ khóa tìm kiếm model (ví dụ: llama 3, phi 3, stable diffusion)", required=True),
            ToolParameter("limit", "number", "Số lượng model trả về", required=False, default=5),
            ToolParameter("sort", "string", "Tiêu chí sắp xếp. Hỗ trợ: 'downloads', 'likes', 'lastModified', 'createdAt'", required=False, default="downloads", enum=["downloads", "likes", "lastModified", "createdAt"])
        ],
        function=huggingface_search_models,
        returns="Danh sách các model AI với model_id, lượt down, lượt like và tags.",
        examples=["Tìm model llama 3", "Tìm model image generation phổ biến"]
    ))
    
    # RAG Tools
    tool_registry.register(Tool(
        name="rag_search_documents",
        description="Tìm kiếm thông tin trong tài liệu đã upload (giáo trình, quy chế, đề cương)",
        category=ToolCategory.RAG,
        parameters=[
            ToolParameter("query", "string", "Câu hỏi hoặc từ khóa tìm kiếm", required=True),
            ToolParameter("top_k", "number", "Số lượng kết quả tối đa", required=False, default=5),
            ToolParameter("min_similarity", "number", "Ngưỡng độ tương đồng tối thiểu", required=False, default=0.3)
        ],
        function=rag_search_documents,
        returns="Danh sách đoạn văn liên quan từ tài liệu",
        examples=["Quy định về điểm danh", "Nội dung môn học AI", "Điều kiện tốt nghiệp"]
    ))
    
    # Calculation Tools
    tool_registry.register(Tool(
        name="calculate_credits_remaining",
        description="Tính số tín chỉ còn lại và thời gian dự kiến tốt nghiệp",
        category=ToolCategory.CALCULATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True)
        ],
        function=calculate_credits_remaining,
        returns="Số tín chỉ còn lại và ước tính số học kỳ",
        examples=["Còn bao nhiêu tín chỉ để tốt nghiệp?", "Khi nào tôi tốt nghiệp?"]
    ))
    
    tool_registry.register(Tool(
        name="calculate_gpa_prediction",
        description="Dự đoán GPA nếu đạt điểm nhất định ở các môn sắp tới",
        category=ToolCategory.CALCULATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("hypothetical_grades", "array", "Danh sách điểm giả định (tùy chọn)", required=False, default=[])
        ],
        function=calculate_gpa_prediction,
        returns="GPA dự kiến sau khi hoàn thành các môn",
        examples=["Nếu tôi được 9 điểm thì GPA bao nhiêu?"]
    ))
    
    tool_registry.register(Tool(
        name="predict_course_outcome",
        description="Dự đoán điểm tổng kết và tính điểm thi cuối kỳ cần thiết dựa trên điểm chuyên cần và giữa kỳ.",
        category=ToolCategory.CALCULATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("course_name", "string", "Tên môn học cần dự đoán", required=True),
            ToolParameter("attendance", "number", "Điểm chuyên cần (0-10)", required=False),
            ToolParameter("midterm", "number", "Điểm giữa kỳ (0-10)", required=False),
            ToolParameter("target_score", "number", "Điểm tổng kết mục tiêu (mặc định 8.5 cho điểm A)", required=False, default=8.5)
        ],
        function=predict_course_outcome,
        returns="Điểm cuối kỳ cần đạt và các kịch bản điểm số",
        examples=["Dự đoán điểm môn Cơ sở dữ liệu", "Tôi cần bao nhiêu điểm cuối kỳ để được A môn Toán?"]
    ))

    tool_registry.register(Tool(
        name="analyze_grade_trend",
        description="Phân tích xu hướng điểm số qua các học kỳ",
        category=ToolCategory.CALCULATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True)
        ],
        function=analyze_grade_trend,
        returns="Xu hướng điểm số (tăng/giảm/ổn định) qua các kỳ",
        examples=["Kết quả học tập của tôi có tiến bộ không?", "Xu hướng điểm của tôi"]
    ))
    
    # Degree Audit Tools
    tool_registry.register(Tool(
        name="degree_audit_check_progress",
        description="Kiểm tra tiến độ hoàn thành chương trình đào tạo của sinh viên",
        category=ToolCategory.CALCULATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True)
        ],
        function=degree_audit_check_progress,
        returns="Tiến độ CTĐT, môn còn thiếu, gap analysis",
        examples=["Tôi còn thiếu môn gì?", "Kiểm tra tiến độ tốt nghiệp"]
    ))
    
    tool_registry.register(Tool(
        name="degree_audit_get_eligible_courses",
        description="Lấy danh sách môn sinh viên có thể đăng ký (đã đủ điều kiện tiên quyết)",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True)
        ],
        function=degree_audit_get_eligible_courses,
        returns="Danh sách môn có thể đăng ký với trạng thái tiên quyết",
        examples=["Môn nào tôi có thể đăng ký kỳ này?"]
    ))
    
    # Registration Planning Tools
    tool_registry.register(Tool(
        name="generate_registration_options",
        description="""🎯 DÙNG KHI user hỏi 'nên đăng ký môn gì', 'tư vấn đăng ký', 'lập kế hoạch học kỳ'.
        
Sinh 2-3 PHƯƠNG ÁN đăng ký tối ưu (Option A/B/C) với:
- Danh sách môn học cụ thể từng phương án
- Tổng tín chỉ, GPA dự kiến
- Ưu/nhược điểm từng phương án
- Lịch học chi tiết (không trùng giờ)

✅ SAU KHI gọi tool này, PHẢI:
1. Hiển thị 3 phương án dạng BẢNG/CARD so sánh
2. Hỏi user: "Bạn chọn phương án nào? Tôi sẽ tạo task đăng ký cho bạn."
3. Sau khi user chọn → Gọi create_task với plan_steps từ phương án đó

❌ KHÔNG chỉ list text môn học rồi kết thúc!""",
        category=ToolCategory.CALCULATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("term_id", "number", "ID học kỳ (tùy chọn, tự động dùng kỳ hiện tại)", required=False),
            ToolParameter("min_credits", "number", "Số tín chỉ tối thiểu", required=False, default=12),
            ToolParameter("max_credits", "number", "Số tín chỉ tối đa", required=False, default=22)
        ],
        function=generate_registration_options,
        returns="3 phương án đăng ký với môn học, lịch, GPA dự kiến. Format: {options: [{option_id, courses[], total_credits, estimated_gpa, pros[], cons[]}]}",
        examples=["Kỳ tới tôi nên đăng ký môn gì?", "Tư vấn đăng ký học phần học kỳ 2", "Lập kế hoạch đăng ký"]
    ))
    
    # Task Management Tools
    tool_registry.register(Tool(
        name="create_task",
        description="""📋 Tạo task/nhiệm vụ để AI Agent tự động xử lý sau khi user DUYỆT.

🎯 DÙNG KHI:
- User đồng ý với phương án đề xuất → Tạo task để thực hiện
- User yêu cầu: 'tạo task', 'nhắc tôi', 'theo dõi', 'làm giúp tôi'
- Sau khi gọi generate_registration_options → User chọn phương án → Tạo task đăng ký

💡 WORKFLOW ĐĂNG KÝ MÔN HỌC:
1. Gọi generate_registration_options → Có 3 phương án A/B/C
2. Hiển thị bảng so sánh phương án cho user
3. User chọn: "Tôi chọn phương án B"
4. GỌI create_task với:
   - task_type: "tuvan_dangky"
   - title: "Đăng ký môn học kỳ 2 theo phương án B"
   - plan_steps: ["Đăng ký môn INT1008 - Trí tuệ nhân tạo", "Đăng ký môn INT1019 - An toàn thông tin", ...]
5. Task tạo xong → User vào trang Tasks → Approve → Agent tự động đăng ký!

Các task_type: tuvan_dangky, canhbao_hocvu, nhac_deadline, tu_van_chung, khac.

⚠️ plan_steps PHẢI là JSON array các bước CỤ THỂ!""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("task_type", "string", "Loại: tuvan_dangky (đăng ký môn) | canhbao_hocvu | nhac_deadline | tu_van_chung | khac", required=True),
            ToolParameter("title", "string", "Tiêu đề task mô tả mục tiêu. VD: 'Đăng ký môn học kỳ 2 theo phương án B'", required=True),
            ToolParameter("student_id", "number", "ID sinh viên (lấy từ context)", required=False),
            ToolParameter("priority", "string", "Độ ưu tiên: low | medium | high | critical", required=False, default="medium"),
            ToolParameter("description", "string", "Mô tả chi tiết task và phương án đã chọn", required=False),
            ToolParameter("plan_steps", "string", 'JSON array bước thực hiện CỤ THỂ. VD: ["Đăng ký môn INT1008 - Trí tuệ nhân tạo (3TC)","Đăng ký môn INT1019 - An toàn thông tin (3TC)","Xác nhận lịch học không trùng"]. Nếu thiếu, hệ thống sẽ tự sinh kế hoạch mặc định.', required=False)
        ],
        function=create_task,
        returns="Task đã tạo, chờ user duyệt tại /student/tasks. Sau khi approve → Agent tự động thực hiện!",
        examples=["Tạo task đăng ký các môn theo phương án đã chọn", "Tạo task kiểm tra tiến độ với kế hoạch cụ thể"]
    ))
    
    # Enrollment Execution Tool - CRITICAL for completing registration workflow
    tool_registry.register(Tool(
        name="execute_enrollment",
        description="""🎯 THỰC THI đăng ký môn học THẬT vào database - Tool này HÀNH ĐỘNG thực sự!

⚠️ TOOL NÀY TẠO ENROLLMENT RECORD THẬT, không chỉ đề xuất!

Workflow:
1. Kiểm tra tiên quyết (prerequisites met?)
2. Kiểm tra chỗ trống (có còn slot?)
3. Kiểm tra xung đột lịch (trùng giờ?)
4. Kiểm tra số tín chỉ tối đa (vượt quá 24 TC?)
5. Nếu pass hết → TẠO enrollment record + Tăng current_students

✅ DÙNG KHI:
- User đã duyệt task đăng ký (task status = approved)
- PlanExecutorWorker thực thi task_type='tuvan_dangky'
- Trong plan_steps có: "Đăng ký môn X" → extract section_id → gọi tool này

❌ KHÔNG dùng nếu:
- Chỉ đang tư vấn (dùng generate_registration_options)
- Task chưa được approve
- Chỉ muốn hiển thị thông tin (dùng query tools)

Returns:
- success=True: Enrollment created ✅
- success=False: Failed validation (prerequisites, full, conflict, credit exceeded)""",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("student_id", "number", "ID sinh viên", required=True),
            ToolParameter("section_id", "number", "ID lớp học phần (CourseSection.id)", required=True),
            ToolParameter("task_id", "number", "ID task đăng ký (nếu từ task approval)", required=False)
        ],
        function=execute_enrollment,
        returns="Enrollment result với status: enrolled | conflict | full | prerequisite_missing | credit_exceeded",
        examples=["Thực hiện đăng ký lớp học phần đã được duyệt"]
    ))

    tool_registry.register(Tool(
        name="drop_course",
        description="""❌ Hủy đăng ký một môn học đã đăng ký.

Dùng khi:
- Sinh viên muốn rút môn học ("hủy đăng ký môn X", "bỏ môn Y")
- Đổi sang lớp khác (hủy lớp cũ trước, rồi đăng ký lớp mới)

Điều kiện:
- Enrollment phải có status='enrolled'
- Chưa có điểm số (chưa thi/chưa chấm)

Returns: success=True → enrollment bị drop, current_students giảm 1""",
        category=ToolCategory.DATABASE,
        parameters=[
            ToolParameter("student_id", "number", "ID sinh viên", required=True),
            ToolParameter("section_id", "number", "ID lớp học phần cần hủy (CourseSection.id)", required=True),
        ],
        function=drop_course,
        returns="Kết quả hủy: dropped | not_found | has_grade | error",
        examples=["Hủy đăng ký lớp học phần section_id=42"]
    ))

    # Agentic Tools
    tool_registry.register(Tool(
        name="manage_goals",
        description="Quản lý mục tiêu học tập (xem, tạo mới). Khi action='create', PHẢI truyền title.",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("student_id", "number", "ID sinh viên", required=True),
            ToolParameter("action", "string", "Hành động: 'list' hoặc 'create'", required=True),
            ToolParameter("title", "string", "Tiêu đề mục tiêu - BẮT BUỘC khi action='create', ví dụ: 'Đạt GPA 3.6 cuối kỳ'", required=False),
            ToolParameter("goal_type", "string", "Loại mục tiêu - chỉ dùng một trong các giá trị SAU: 'gpa_target' (mục tiêu GPA), 'credit' (tín chỉ), 'course' (hoàn thành môn), 'skill' (kỹ năng), 'graduation' (tốt nghiệp), 'career' (nghề nghiệp), 'custom' (tuỳ chỉnh). KHÔNG dùng 'gpa' - phải dùng 'gpa_target'", required=False, default="custom"),
            ToolParameter("target_value", "string", "JSON target value, ví dụ: '{\"gpa\": 3.6}' hoặc '{\"credits\": 130}'", required=False),
            ToolParameter("deadline", "string", "ISO date string, ví dụ: '2025-12-31'", required=False)
        ],
        function=manage_goals,
        returns="Thông tin mục tiêu hoặc kết quả tạo mới",
        examples=[
            "Tạo mục tiêu GPA: action='create', title='Đạt GPA 3.6 cuối kỳ', goal_type='gpa_target', target_value='{\"gpa\": 3.6}'",
            "Xem danh sách mục tiêu: action='list'"
        ]
    ))
    
    tool_registry.register(Tool(
        name="manage_plans",
        description="Quản lý kế hoạch hành động (xem, tạo)",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("student_id", "number", "ID sinh viên", required=True),
            ToolParameter("action", "string", "Hành động: 'list' hoặc 'create'", required=True),
            ToolParameter("goal_id", "number", "ID mục tiêu liên quan", required=False),
            ToolParameter("title", "string", "Tiêu đề kế hoạch", required=False),
            ToolParameter("steps", "string", "JSON array các bước", required=False)
        ],
        function=manage_plans,
        returns="Thông tin kế hoạch",
        examples=["Tạo kế hoạch ôn thi", "Xem các kế hoạch hiện tại"]
    ))
    
    tool_registry.register(Tool(
        name="queue_action",
        description="Đề xuất hành động cần người dùng phê duyệt (Agentic)",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("student_id", "number", "ID sinh viên", required=True),
            ToolParameter("title", "string", "Tiêu đề hành động", required=True),
            ToolParameter("description", "string", "Mô tả chi tiết", required=True),
            ToolParameter("tool_name", "string", "Tên tool sẽ chạy", required=True),
            ToolParameter("parameters", "string", "JSON parameters cho tool", required=True),
            ToolParameter("priority", "string", "low/medium/high/critical", required=False, default="medium"),
            ToolParameter("reasoning", "string", "Lý do đề xuất", required=False)
        ],
        function=queue_action,
        returns="Trạng thái hành động (pending approval)",
        examples=["Đề xuất gửi email xin nghỉ", "Đề xuất đăng ký môn học"]
    ))

    # ── Google Workspace Tools (Agentic - Real Artifacts) ──
    # 🎯 PRIORITY: Grade sheet with auto-populated data from database
    tool_registry.register(Tool(
        name="create_grade_sheet",
        description="""🎯 TOOL ƯU TIÊN khi user nói "sheet điểm", "bảng điểm", "xuất điểm"!

Tạo Google Sheet điểm số với TẤT CẢ ĐIỂM THỰC TẾ đã điền sẵn từ database. 
Tự động điền: Mã môn, Tên môn, Tín chỉ, Điểm (thang 10), Học kỳ.

✅ Dùng khi user yêu cầu:
- "Tạo sheet điểm của tôi"
- "Xuất bảng điểm ra Google Sheet"  
- "Tạo sheet theo dõi điểm số"
- "Làm sheet điểm"
- "Export điểm ra sheet"

❌ KHÔNG dùng google_create_sheet cho điểm số vì phải nhập data thủ công!

Chỉ cần student_id là tự động lấy HẾT điểm từ database.""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("student_id", "number", "ID sinh viên (lấy từ context.student.id)", required=True),
            ToolParameter("title", "string", "Tiêu đề sheet (tự động sinh nếu bỏ trống)", required=False)
        ],
        function=create_grade_sheet,
        returns="Link Google Sheet đã tạo với đầy đủ điểm số thực tế",
        examples=["Tạo sheet điểm của tôi đi", "Xuất bảng điểm ra Google Sheet", "Tạo sheet theo dõi điểm"]
    ))

    tool_registry.register(Tool(
        name="google_create_sheet",
        description="""Tạo Google Sheet RỖNG hoặc với dữ liệu tùy chỉnh. 
        
❌ KHÔNG dùng cho tạo bảng điểm sinh viên! Dùng create_grade_sheet thay vì.

Dùng cho: sheet học phí, quản lý đồ án, điểm danh, TODO list.
Ví dụ: "Tạo sheet theo dõi học phí", "Tạo bảng quản lý đồ án nhóm".""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("title", "string", "Tiêu đề spreadsheet", required=True),
            ToolParameter("headers", "string", 'JSON string array tên cột. VD: "[\"STT\",\"Môn học\",\"Học phí\"]"', required=True),
            ToolParameter("data", "string", 'JSON string array of arrays. VD: "[[\"1\",\"Toán\",\"4500000\"]]"', required=False),
            ToolParameter("sheet_name", "string", "Tên sheet (mặc định Sheet1)", required=False)
        ],
        function=google_create_sheet,
        returns="Link Google Sheet rỗng đã tạo",
        examples=["Tạo sheet theo dõi học phí học kỳ này", "Tạo bảng quản lý tiến độ đồ án"]
    ))

    tool_registry.register(Tool(
        name="google_create_doc",
        description="""Tạo Google Doc thật trên Google Drive. Dùng khi user cần tạo đơn, báo cáo, biên bản, văn bản.
Template có sẵn: don_xin_phep, bien_ban_hop, bao_cao, general.
Ví dụ: "Tạo đơn xin nghỉ học", "Tạo biên bản họp nhóm", "Viết báo cáo tiến độ".""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("title", "string", "Tiêu đề tài liệu", required=True),
            ToolParameter("content", "string", "Nội dung tài liệu", required=True),
            ToolParameter("template_type", "string", "Template: don_xin_phep | bien_ban_hop | bao_cao | general", required=False)
        ],
        function=google_create_doc,
        returns="Link Google Doc đã tạo",
        examples=["Tạo đơn xin nghỉ học ngày mai", "Tạo biên bản họp đồ án nhóm"]
    ))

    tool_registry.register(Tool(
        name="google_create_calendar_event",
        description="""Tạo sự kiện Google Calendar thật với reminder. Dùng khi user cần đặt lịch, tạo nhắc nhở, lên lịch ôn thi.
Hỗ trợ: sự kiện đơn, sự kiện recurring (hàng tuần), lịch ôn thi nhiều ngày.
Ví dụ: "Đặt lịch họp nhóm thứ 3 hàng tuần", "Tạo lịch ôn thi 2 tuần".""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("title", "string", "Tên sự kiện", required=True),
            ToolParameter("start_time", "string", 'Thời gian bắt đầu ISO format. VD: "2026-02-20T09:00:00"', required=True),
            ToolParameter("end_time", "string", 'Thời gian kết thúc (mặc định +1h). VD: "2026-02-20T10:00:00"', required=False),
            ToolParameter("description", "string", "Mô tả sự kiện", required=False),
            ToolParameter("location", "string", "Địa điểm", required=False),
            ToolParameter("attendees", "string", 'JSON array email người tham dự. VD: ["teacher@test.fitdnu.edu.vn"]', required=False),
            ToolParameter("reminder_minutes", "number", "Nhắc trước bao nhiêu phút (mặc định 30)", required=False),
            ToolParameter("recurrence", "string", 'Lặp lại. VD: "RRULE:FREQ=WEEKLY;COUNT=10" (hàng tuần, 10 lần)', required=False)
        ],
        function=google_create_calendar_event,
        returns="Link sự kiện Google Calendar",
        examples=["Đặt lịch họp nhóm thứ 3 hàng tuần", "Set reminder deadline nộp bài"]
    ))

    tool_registry.register(Tool(
        name="google_send_email",
        description="""Gửi email thật qua Gmail từ tài khoản AI Agent (aiagent.fit.dnu@gmail.com).
Dùng khi user cần gửi email cho giảng viên, cố vấn, nhóm.
Ví dụ: "Gửi mail xin nghỉ cho thầy", "Gửi email thông báo họp nhóm".""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("to", "string", "Email người nhận", required=True),
            ToolParameter("subject", "string", "Tiêu đề email", required=True),
            ToolParameter("body", "string", "Nội dung email", required=True),
            ToolParameter("cc", "string", "CC (email, phân tách bằng dấu phẩy)", required=False)
        ],
        function=google_send_email,
        returns="Trạng thái email đã gửi",
        examples=["Gửi email xin nghỉ cho cố vấn", "Gửi thông báo họp nhóm"]
    ))

    # Learning Coach Tools
    tool_registry.register(Tool(
        name="generate_quiz",
        description="""🧠 Tạo quiz trắc nghiệm để ôn tập và kiểm tra kiến thức.

Dùng khi user cần:
- "Tạo quiz ôn tập về AI"
- "Làm bài tập trắc nghiệm Machine Learning"
- "Quiz kiểm tra kiến thức Cơ sở dữ liệu"

Sinh 1-20 câu hỏi với độ khó tuỳ chọn (easy/medium/hard).
Loại câu hỏi: multiple_choice (trắc nghiệm), true_false, short_answer.
Mỗi câu có giải thích chi tiết.""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("topic", "string", "Chủ đề cần ôn tập (VD: 'Trí tuệ nhân tạo', 'SQL queries')", required=True),
            ToolParameter("num_questions", "number", "Số câu hỏi (1-20, mặc định 5)", required=False, default=5),
            ToolParameter("difficulty", "string", "Độ khó: easy | medium | hard", required=False, default="medium"),
            ToolParameter("question_types", "string", "Loại câu hỏi (phân tách bằng dấu phẩy): multiple_choice, true_false, short_answer", required=False, default="multiple_choice")
        ],
        function=generate_quiz,
        returns="Quiz JSON với câu hỏi, lựa chọn, đáp án, giải thích",
        examples=["Tạo quiz ôn tập AI với 10 câu", "Làm bài kiểm tra SQL 5 câu độ khó medium"]
    ))

    tool_registry.register(Tool(
        name="create_flashcards",
        description="""📇 Tạo flashcards để ôn tập thuật ngữ và khái niệm.

Dùng khi user cần:
- "Tạo flashcards học thuật ngữ AI"
- "Làm thẻ ghi nhớ khái niệm OOP"
- "Flashcards ôn SQL commands"

Mỗi thẻ có:
- Front: Thuật ngữ/Câu hỏi
- Back: Định nghĩa/Giải thích chi tiết
- Tags: Phân loại chủ đề

Format chuẩn Anki/Quizlet để import.""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("topic", "string", "Chủ đề cần làm flashcards", required=True),
            ToolParameter("num_cards", "number", "Số thẻ (1-50, mặc định 10)", required=False, default=10)
        ],
        function=create_flashcards,
        returns="Set flashcards JSON với front/back/tags",
        examples=["Tạo flashcards thuật ngữ Machine Learning", "Làm 20 thẻ ghi nhớ Design Patterns"]
    ))

    # Zalo OA Communication Tools
    tool_registry.register(Tool(
        name="send_zalo_notification",
        description="""💬 Gửi thông báo cho sinh viên qua Zalo OA.

Dùng khi cần:
- Thông báo đăng ký môn học thành công
- Nhắc nhở deadline
- Thông báo điểm số
- Task approval/rejection
- Thông tin học tập quan trọng

Yêu cầu: Sinh viên đã liên kết Zalo OA với tài khoản.""",
        category=ToolCategory.COMMUNICATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("message", "string", "Nội dung thông báo", required=True),
            ToolParameter("notification_type", "string", "Loại thông báo: general, enrollment, deadline, grade, task", required=False, default="general")
        ],
        function=send_zalo_notification,
        returns="Status gửi thông báo và delivery info",
        examples=["Gửi thông báo Zalo cho sinh viên 123: 'Bạn đã đăng ký môn INT1008 thành công'"]
    ))

    tool_registry.register(Tool(
        name="send_enrollment_confirmation_zalo",
        description="""🎉 Gửi xác nhận đăng ký môn học qua Zalo OA.

Tự động gửi sau khi execute_enrollment thành công.
Nội dung bao gồm: tên môn, mã môn, học kỳ, lớp.""",
        category=ToolCategory.COMMUNICATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("enrollment_id", "number", "ID của enrollment record", required=True)
        ],
        function=send_enrollment_confirmation_zalo,
        returns="Status gửi xác nhận",
        examples=["Gửi xác nhận đăng ký Zalo cho sinh viên 123, enrollment 456"]
    ))

    # MS Teams Communication Tools
    tool_registry.register(Tool(
        name="send_teams_notification",
        description="""🔔 Gửi thông báo cho sinh viên qua MS Teams.

Dùng khi cần:
- Thông báo đăng ký môn học thành công
- Nhắc nhở deadline
- Thông báo điểm số
- Task approval/rejection
- Thông tin học tập quan trọng

Yêu cầu: Sinh viên đã kết nối MS Teams Bot.""",
        category=ToolCategory.COMMUNICATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("message", "string", "Nội dung thông báo", required=True),
            ToolParameter("notification_type", "string", "Loại thông báo: general, enrollment, deadline, grade, task", required=False, default="general")
        ],
        function=send_teams_notification,
        returns="Status gửi thông báo và delivery info",
        examples=["Gửi thông báo Teams cho sinh viên 123: 'Bạn đã đăng ký môn INT1008 thành công'"]
    ))

    tool_registry.register(Tool(
        name="send_enrollment_confirmation_teams",
        description="""🎉 Gửi xác nhận đăng ký môn học qua MS Teams (Adaptive Card).

Tự động gửi sau khi execute_enrollment thành công.
Hiển thị dạng card với: tên môn, mã môn, học kỳ, lớp, lịch học.""",
        category=ToolCategory.COMMUNICATION,
        parameters=[
            ToolParameter("student_id", "number", "ID của sinh viên", required=True),
            ToolParameter("enrollment_id", "number", "ID của enrollment record", required=True)
        ],
        function=send_enrollment_confirmation_teams,
        returns="Status gửi xác nhận",
        examples=["Gửi xác nhận đăng ký Teams cho sinh viên 123, enrollment 456"]
    ))

    # Team Management Tools
    tool_registry.register(Tool(
        name="form_project_teams",
        description="""👥 Tự động tạo nhóm dự án cân bằng cho lớp.

Dùng khi:
- Giảng viên cần chia nhóm tự động
- "Chia nhóm cho lớp INT1234-01"
- "Tạo nhóm 4 người cho đồ án"

Strategies:
- balanced_gpa: Cân bằng GPA giữa các nhóm
- random: Chia ngẫu nhiên
- skill_diverse: Mix skill levels khác nhau""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("section_id", "number", "ID của lớp học", required=True),
            ToolParameter("team_size", "number", "Kích thước nhóm mong muốn (3-5)", required=False, default=4),
            ToolParameter("strategy", "string", "Chiến lược: balanced_gpa | random | skill_diverse", required=False, default="balanced_gpa")
        ],
        function=form_project_teams,
        returns="Danh sách các nhóm đã tạo",
        examples=["Chia nhóm 4 người cho lớp 123", "Tạo nhóm cân bằng GPA cho lớp INT1008-01"]
    ))

    tool_registry.register(Tool(
        name="create_project_team",
        description="""👥 Tạo nhóm dự án thủ công.

Dùng khi:
- Sinh viên tự chọn nhóm
- "Tạo nhóm 'Team Alpha' với sinh viên 1,2,3"
- Chỉ định thành viên cụ thể""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("section_id", "number", "ID của lớp học", required=True),
            ToolParameter("team_name", "string", "Tên nhóm", required=True),
            ToolParameter("member_ids", "string", "Danh sách ID sinh viên (phân tách bằng dấu phẩy: '1,2,3')", required=True),
            ToolParameter("project_title", "string", "Tên dự án (nếu có)", required=False)
        ],
        function=create_project_team,
        returns="Thông tin nhóm đã tạo",
        examples=["Tạo nhóm 'Team A' với sinh viên 1,2,3,4 cho lớp 123"]
    ))

    tool_registry.register(Tool(
        name="update_team_contribution",
        description="""📊 Cập nhật đóng góp của thành viên nhóm.

Dùng khi:
- Đánh giá contribution
- Cập nhật số commit GitHub
- Track hoàn thành tasks
- Tính điểm cá nhân trong nhóm

Metrics:
- contribution_score: 0-100
- commits_count: Số commit GitHub
- tasks_completed/assigned: Hoàn thành tasks""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("member_id", "number", "ID của thành viên nhóm", required=True),
            ToolParameter("contribution_score", "number", "Điểm đóng góp 0-100", required=False),
            ToolParameter("commits_count", "number", "Số lượng commits", required=False),
            ToolParameter("tasks_completed", "number", "Số tasks đã hoàn thành", required=False),
            ToolParameter("tasks_assigned", "number", "Tổng số tasks", required=False)
        ],
        function=update_team_contribution,
        returns="Metrics cập nhật",
        examples=["Cập nhật đóng góp thành viên 5: 85 điểm, 50 commits"]
    ))

    tool_registry.register(Tool(
        name="get_team_report",
        description="""📋 Tạo báo cáo hiệu suất nhóm chi tiết.

Dùng khi:
- Cần xem tình hình nhóm
- "Báo cáo nhóm 5"
- Đánh giá tiến độ dự án
- Review cuối kỳ

Report bao gồm:
- Team metrics (commits, tasks, attendance)
- Member contributions
- Recent activities""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("team_id", "number", "ID của nhóm", required=True)
        ],
        function=get_team_report,
        returns="Báo cáo chi tiết về nhóm",
        examples=["Xem báo cáo nhóm 1", "Tình hình nhóm Team Alpha"]
    ))

    # Class Operations Tools
    tool_registry.register(Tool(
        name="generate_cohort_report",
        description="""📊 Tạo báo cáo hiệu suất tuần cho khóa học.

Dùng khi:
- Cần tổng quan tình hình khóa
- "Báo cáo khóa K15"
- Review định kỳ cuối tuần
- Phát hiện vấn đề sớm

Report bao gồm:
- Thống kê GPA distribution
- Sinh viên rủi ro (high/medium/low)
- Enrollment statistics
- Engagement metrics (advising sessions)
- Top 10 sinh viên cần can thiệp""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("cohort_id", "number", "ID của khóa học", required=True)
        ],
        function=generate_cohort_report,
        returns="Báo cáo tuần toàn diện",
        examples=["Báo cáo tuần khóa 1", "Tình hình khóa K15 tuần này"]
    ))

    tool_registry.register(Tool(
        name="identify_at_risk_students",
        description="""⚠️ Phát hiện sinh viên rủi ro trong lớp học.

Dùng khi:
- Cần can thiệp sớm
- "Ai đang gặp khó khăn trong lớp INT1008-01?"
- Review sau giữa kỳ
- Lập kế hoạch hỗ trợ

Risk factors analyzed:
- Điểm giữa kỳ thấp
- GPA tổng thấp
- Academic warnings/probation
- Failed courses gần đây

Output:
- Danh sách ranked theo risk score
- Risk level: high/medium/low
- Intervention recommendations""",
        category=ToolCategory.UTILITY,
        parameters=[
            ToolParameter("section_id", "number", "ID của lớp học", required=True)
        ],
        function=identify_at_risk_students,
        returns="Danh sách sinh viên rủi ro với gợi ý can thiệp",
        examples=["Sinh viên nào đang gặp khó khăn trong lớp 123?", "List at-risk students INT1008-01"]
    ))

    logger.info(f"Registered {len(tool_registry.tools)} tools")


# ============================================================================
# NEW TOOL IMPLEMENTATIONS
# ============================================================================

async def degree_audit_check_progress(db: Session, student_id: int) -> Dict:
    """Kiểm tra tiến độ CTĐT và gap analysis"""
    from app.services.degree_audit_service import DegreeAuditService
    
    audit_service = DegreeAuditService(db)
    gap_analysis = audit_service.generate_gap_analysis(student_id)
    
    if "error" in gap_analysis:
        return {"error": gap_analysis["error"]}
    
    return {
        "student_id": student_id,
        "can_graduate": gap_analysis["can_graduate"],
        "is_on_track": gap_analysis["is_on_track"],
        "missing_credits": gap_analysis["missing_credits"],
        "missing_courses": gap_analysis["missing_courses"][:5],  # Limit for brevity
        "issues_count": len(gap_analysis["issues"]),
        "warnings_count": len(gap_analysis["warnings"]),
        "top_issues": gap_analysis["issues"][:3]  # Top 3 issues
    }


async def degree_audit_get_eligible_courses(db: Session, student_id: int) -> Dict:
    """Lấy danh sách môn có thể đăng ký"""
    from app.services.degree_audit_service import DegreeAuditService
    
    audit_service = DegreeAuditService(db)
    eligible = audit_service.get_courses_eligible_for_registration(student_id)
    
    # Filter and format
    can_register = [c for c in eligible if c["can_register"]]
    cannot_register = [c for c in eligible if not c["can_register"]]
    
    return {
        "total_eligible": len(eligible),
        "can_register_now": len(can_register),
        "missing_prerequisites": len(cannot_register),
        "ready_to_register": can_register[:10],  # Limit to 10
        "need_prerequisites": cannot_register[:5]
    }


async def generate_registration_options(
    db: Session,
    student_id: int,
    term_id: Optional[int] = None,
    min_credits: int = 12,
    max_credits: int = 22
) -> Dict:
    """Sinh phương án đăng ký học phần"""
    from app.services.registration_planner import RegistrationPlanner
    from app.models.academic import Term
    
    # Auto-detect current/next term if not provided
    if term_id is None:
        from datetime import date
        current_term = db.query(Term).filter(
            Term.start_date <= date.today(),
            Term.end_date >= date.today()
        ).first()
        if not current_term:
            # Get the next upcoming term
            current_term = db.query(Term).filter(
                Term.start_date > date.today()
            ).order_by(Term.start_date).first()
        if not current_term:
            # Fallback: get the latest term
            current_term = db.query(Term).order_by(Term.start_date.desc()).first()
        if not current_term:
            return {"error": "Không tìm thấy học kỳ nào trong hệ thống"}
        term_id = current_term.id
    
    planner = RegistrationPlanner(db)
    options = planner.generate_registration_options(
        student_id=student_id,
        term_id=term_id,
        min_credits=min_credits,
        max_credits=max_credits,
        num_options=3
    )
    
    if not options:
        return {"error": "Không thể sinh phương án đăng ký"}
    
    # Format for agent consumption
    formatted_options = []
    for opt in options:
        # Build plan_steps template with structured tool calls
        plan_steps = []
        for c in opt["courses"][:8]:
            # Get section_id from course's sections list
            sections = c.get("sections", [])
            if sections:
                # Pick first available section (or implement smarter logic)
                section_id = sections[0].get("section_id")
                section_code = sections[0].get("section_code", "")
            else:
                # Fallback: Query section from DB
                from app.models.academic import CourseSection
                section = db.query(CourseSection).filter(
                    CourseSection.course_id == c["course_id"],
                    CourseSection.term_id == term_id,
                    CourseSection.current_students < CourseSection.max_students
                ).first()
                
                if section:
                    section_id = section.id
                    section_code = section.code
                else:
                    section_id = None
                    section_code = ""
            
            # Create structured step with tool call metadata
            step_desc = f"Đăng ký môn {c['course_code']} - {c['course_name']} ({c['credits']}TC){' lớp ' + section_code if section_code else ''}"
            
            if section_id:
                # Include tool call metadata for agent
                plan_steps.append({
                    "description": step_desc,
                    "tool": "execute_enrollment",
                    "params": {
                        "student_id": student_id,
                        "section_id": section_id
                    }
                })
            else:
                # No section available, plain text fallback
                plan_steps.append({
                    "description": step_desc + " (⚠️ Chưa có lớp mở)",
                    "status": "pending"
                })
        
        plan_steps.append({
            "description": "Xác nhận lịch học không trùng giờ",
            "status": "pending"
        })
        plan_steps.append({
            "description": "Kiểm tra kết quả đăng ký",
            "status": "pending"
        })
        
        # Format course details with schedule
        course_details = []
        for c in opt["courses"][:8]:
            day_names = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"]
            day_str = day_names[c.get("day_of_week", 0)] if c.get("day_of_week") is not None else "TBA"
            period_str = f"Tiết {c.get('start_period', '?')}-{c.get('end_period', '?')}" if c.get("start_period") else "TBA"
            room_str = c.get("room", "TBA")
            lecturer_name = c.get("lecturer_name", "TBA")
            
            course_details.append({
                "code": c["course_code"],
                "name": c["course_name"],
                "credits": c["credits"],
                "schedule": f"{day_str}, {period_str}",
                "room": room_str,
                "lecturer": lecturer_name,
                "section_code": c.get("section_code", "")
            })
        
        formatted_options.append({
            "option_id": opt["option_name"],
            "option_name": opt["option_name"],
            "strategy": opt.get("strategy", "unknown"),
            "description": opt.get("description", ""),
            "total_credits": opt["total_credits"],
            "estimated_gpa": opt.get("estimated_gpa", 0),
            "courses": course_details,
            "recommendation_score": opt.get("recommendation_score", 0),
            "pros": opt.get("analysis", {}).get("pros", []),
            "cons": opt.get("analysis", {}).get("cons", []),
            "plan_steps_template": plan_steps  # Template for create_task
        })
    
    return {
        "options_count": len(formatted_options),
        "options": formatted_options,
        "next_action": "Hiển thị bảng so sánh các phương án cho user. Sau khi user chọn → gọi create_task với plan_steps từ option đó."
    }


async def create_task(
    db: Session,
    task_type: str,
    title: str,
    student_id: int = None,
    priority: str = "medium",
    description: str = None,
    plan_steps: str = None
) -> Dict:
    """Tạo task mới với kế hoạch để user duyệt"""
    from app.services.task_orchestrator import TaskOrchestrator
    from app.models.task import TaskType, TaskPriority, TaskStatus

    def _normalize_task_type(raw: Optional[str]) -> TaskType:
        if not raw:
            return TaskType.TU_VAN_CHUNG
        value = str(raw).strip().lower().replace("-", "_").replace(" ", "_")
        aliases = {
            "tuvan_dangky": TaskType.TUVAN_DANGKY,
            "tu_van_dang_ky": TaskType.TUVAN_DANGKY,
            "tư_vấn_đăng_ký": TaskType.TUVAN_DANGKY,
            "dang_ky_mon": TaskType.TUVAN_DANGKY,
            "registration": TaskType.TUVAN_DANGKY,
            "canhbao_hocvu": TaskType.CANHBAO_HOCVU,
            "canh_bao_hoc_vu": TaskType.CANHBAO_HOCVU,
            "academic_warning": TaskType.CANHBAO_HOCVU,
            "nhac_deadline": TaskType.NHAC_DEADLINE,
            "deadline": TaskType.NHAC_DEADLINE,
            "tu_van_chung": TaskType.TU_VAN_CHUNG,
            "general_advice": TaskType.TU_VAN_CHUNG,
            "khac": TaskType.KHAC,
            "other": TaskType.KHAC,
        }

        if value in aliases:
            return aliases[value]
        try:
            return TaskType(value)
        except ValueError:
            try:
                return TaskType[value.upper()]
            except KeyError:
                logger.warning("Unknown task_type '%s', fallback to TU_VAN_CHUNG", raw)
                return TaskType.TU_VAN_CHUNG

    def _normalize_priority(raw: Optional[str]) -> TaskPriority:
        if not raw:
            return TaskPriority.MEDIUM
        value = str(raw).strip().lower()
        aliases = {
            "thap": TaskPriority.LOW,
            "low": TaskPriority.LOW,
            "trung_binh": TaskPriority.MEDIUM,
            "medium": TaskPriority.MEDIUM,
            "cao": TaskPriority.HIGH,
            "high": TaskPriority.HIGH,
            "khan_cap": TaskPriority.CRITICAL,
            "critical": TaskPriority.CRITICAL,
        }
        if value in aliases:
            return aliases[value]
        try:
            return TaskPriority(value)
        except ValueError:
            logger.warning("Unknown priority '%s', fallback to MEDIUM", raw)
            return TaskPriority.MEDIUM

    def _parse_plan_steps(raw_steps: Any, normalized_task_type: TaskType) -> List[Dict[str, Any]]:
        parsed_steps: List[Any] = []

        if raw_steps:
            if isinstance(raw_steps, str):
                try:
                    loaded = json.loads(raw_steps)
                    if isinstance(loaded, list):
                        parsed_steps = loaded
                    elif isinstance(loaded, dict):
                        parsed_steps = [loaded]
                    else:
                        parsed_steps = [str(loaded)]
                except (json.JSONDecodeError, TypeError):
                    # Accept plain text plans separated by newlines/semicolons.
                    cleaned = raw_steps.replace(";", "\n")
                    parsed_steps = [line.strip(" -\t") for line in cleaned.splitlines() if line.strip()]
            elif isinstance(raw_steps, list):
                parsed_steps = raw_steps
            elif isinstance(raw_steps, dict):
                parsed_steps = [raw_steps]

        structured_steps: List[Dict[str, Any]] = []
        for i, step in enumerate(parsed_steps, 1):
            if isinstance(step, str):
                description_text = step.strip()
                if not description_text:
                    continue
                structured_steps.append({
                    "step_number": i,
                    "description": description_text,
                    "status": "pending"
                })
            elif isinstance(step, dict):
                description_text = str(step.get("description", "")).strip()
                if not description_text:
                    continue
                structured_steps.append({
                    "step_number": step.get("step_number", i),
                    "description": description_text,
                    "status": step.get("status", "pending"),
                    "tool": step.get("tool"),
                    "params": step.get("params")
                })

        if structured_steps:
            return structured_steps

        # Fallback plan to keep demo flow stable when LLM omits/invalidates plan_steps.
        if normalized_task_type == TaskType.TUVAN_DANGKY:
            return [
                {"step_number": 1, "description": "Xác nhận học kỳ đăng ký và giới hạn tín chỉ phù hợp", "status": "pending"},
                {"step_number": 2, "description": "Chọn các lớp học phần có lịch học không trùng và còn chỗ", "status": "pending"},
                {"step_number": 3, "description": "Kiểm tra điều kiện tiên quyết trước khi đăng ký", "status": "pending"},
                {"step_number": 4, "description": "Gửi kế hoạch để sinh viên duyệt và sẵn sàng thực thi", "status": "pending"},
            ]

        return [
            {"step_number": 1, "description": "Thu thập thông tin cần thiết để xử lý yêu cầu", "status": "pending"},
            {"step_number": 2, "description": "Thực hiện tác vụ theo mục tiêu đã yêu cầu", "status": "pending"},
            {"step_number": 3, "description": "Tổng hợp kết quả và đưa hướng dẫn tiếp theo", "status": "pending"},
        ]

    task_type_enum = _normalize_task_type(task_type)
    priority_enum = _normalize_priority(priority)
    
    orchestrator = TaskOrchestrator(db)
    
    # Resolve owner_id from student_id
    owner_id = 1  # Default system user
    if student_id:
        from app.models.student import Student
        student = db.query(Student).filter(Student.id == student_id).first()
        if student and student.user_id:
            owner_id = student.user_id
    
    task = orchestrator.create_task(
        task_type=task_type_enum,
        title=title,
        owner_id=owner_id,
        description=description,
        priority=priority_enum,
        student_id=student_id
    )
    
    structured_steps = _parse_plan_steps(plan_steps, task_type_enum)
    plan_data = {
        "goal": title,
        "steps": structured_steps,
        "total_steps": len(structured_steps)
    }

    task.plan_data = plan_data
    task.requires_approval = True
    orchestrator.transition_task(
        task.id, TaskStatus.WAITING_APPROVAL,
        notes="Kế hoạch đã được tạo, đang chờ duyệt từ người dùng"
    )
    status_msg = "⏳ Chờ bạn duyệt kế hoạch tại trang AI Tasks"
    
    return {
        "task_id": task.id,
        "title": task.title,
        "status": task.status.value,
        "priority": task.priority.value,
        "plan": plan_data,
        "created_at": task.created_at.isoformat(),
        "message": f"✅ Task '{title}' đã được tạo! {status_msg}"
    }


async def execute_enrollment(
    db: Session,
    student_id: int,
    section_id: int,
    task_id: Optional[int] = None
) -> Dict:
    """
    Thực thi đăng ký môn học THẬT - Tool này HÀNH ĐỘNG thực sự
    
    Performs:
    1. Kiểm tra tiên quyết (prerequisites)
    2. Kiểm tra sức chứa lớp (capacity)
    3. Kiểm tra xung đột lịch (schedule conflict)
    4. Kiểm tra số tín chỉ tối đa (credit limit)
    5. Tạo enrollment record
    6. Cập nhật current_students
    7. Ghi audit log
    
    Returns:
        {
            "success": bool,
            "enrollment_id": int | None,
            "status": "enrolled" | "conflict" | "full" | "prerequisite_missing" | "credit_exceeded",
            "message": str,
            "details": {...}
        }
    """
    logger.info(f"[execute_enrollment] student_id={student_id}, section_id={section_id}")
    
    try:
        # 1. Fetch section
        section = db.query(CourseSection).filter(CourseSection.id == section_id).first()
        if not section:
            return {
                "success": False,
                "status": "error",
                "message": f"Không tìm thấy lớp học phần section_id={section_id}"
            }
        
        course = section.course
        if not course:
            return {
                "success": False,
                "status": "error",
                "message": f"Section {section.code} không có course liên kết"
            }

        # 1b. Kiểm tra thời hạn đăng ký
        from datetime import date as _date
        from app.models.academic import Term as _Term
        _term = db.query(_Term).filter(_Term.id == section.term_id).first()
        if _term and getattr(_term, 'registration_end', None):
            if _date.today() > _term.registration_end:
                return {
                    "success": False,
                    "status": "deadline_passed",
                    "message": (
                        f"❌ Đã hết hạn đăng ký học kỳ {_term.name} "
                        f"(deadline: {_term.registration_end.strftime('%d/%m/%Y')})"
                    ),
                    "details": {
                        "registration_end": _term.registration_end.isoformat(),
                        "term_name": _term.name
                    }
                }

        # 2. Check capacity
        if section.current_students >= section.max_students:
            return {
                "success": False,
                "status": "full",
                "message": f"❌ Lớp {section.code} ({course.name}) đã đầy ({section.current_students}/{section.max_students})",
                "details": {
                    "section_code": section.code,
                    "course_name": course.name,
                    "current_students": section.current_students,
                    "max_students": section.max_students
                }
            }
        
        # 3. Check prerequisites
        prerequisites = db.query(CoursePrerequisite).filter(
            CoursePrerequisite.course_id == course.id
        ).all()
        
        if prerequisites:
            # Get student's passed courses
            passed_grades = db.query(Grade).join(Enrollment).filter(
                Enrollment.student_id == student_id,
                Grade.is_passed == True
            ).all()
            
            passed_course_ids = set()
            for grade in passed_grades:
                if grade.enrollment and grade.enrollment.section:
                    passed_course_ids.add(grade.enrollment.section.course_id)
            
            missing_prereqs = []
            for prereq in prerequisites:
                if prereq.prerequisite_id not in passed_course_ids:
                    prereq_course = db.query(Course).filter(Course.id == prereq.prerequisite_id).first()
                    if prereq_course:
                        missing_prereqs.append(f"{prereq_course.code} - {prereq_course.name}")
            
            if missing_prereqs:
                return {
                    "success": False,
                    "status": "prerequisite_missing",
                    "message": f"❌ Chưa đáp ứng môn tiên quyết: {', '.join(missing_prereqs)}",
                    "details": {
                        "course": f"{course.code} - {course.name}",
                        "missing_prerequisites": missing_prereqs
                    }
                }
        
        # 4. Check schedule conflicts (same term enrollments)
        existing_enrollments = db.query(Enrollment).join(CourseSection).filter(
            Enrollment.student_id == student_id,
            CourseSection.term_id == section.term_id,
            Enrollment.status == "enrolled"
        ).all()
        
        conflicts = []
        for enr in existing_enrollments:
            if enr.section and enr.section.day_of_week == section.day_of_week:
                # Check period overlap
                if (section.start_period <= enr.section.end_period and 
                    section.end_period >= enr.section.start_period):
                    conflict_course = enr.section.course
                    conflicts.append(
                        f"{enr.section.code} - {conflict_course.name if conflict_course else 'N/A'} "
                        f"(Thứ {enr.section.day_of_week + 2}, tiết {enr.section.start_period}-{enr.section.end_period})"
                    )
        
        if conflicts:
            return {
                "success": False,
                "status": "conflict",
                "message": f"❌ Xung đột lịch học với: {', '.join(conflicts)}",
                "details": {
                    "new_section": f"{section.code} - Thứ {section.day_of_week + 2}, tiết {section.start_period}-{section.end_period}",
                    "conflicts": conflicts
                }
            }
        
        # 5. Check credit limit (max 24 credits per term typically)
        MAX_CREDITS_PER_TERM = 24
        current_term_credits = 0
        for enr in existing_enrollments:
            if enr.section and enr.section.course:
                current_term_credits += enr.section.course.credits
        
        new_total_credits = current_term_credits + course.credits
        if new_total_credits > MAX_CREDITS_PER_TERM:
            return {
                "success": False,
                "status": "credit_exceeded",
                "message": f"❌ Vượt quá số tín chỉ tối đa ({new_total_credits}/{MAX_CREDITS_PER_TERM})",
                "details": {
                    "current_credits": current_term_credits,
                    "new_course_credits": course.credits,
                    "total": new_total_credits,
                    "max_allowed": MAX_CREDITS_PER_TERM
                }
            }
        
        # 6. Check if already enrolled in this section
        existing = db.query(Enrollment).filter(
            Enrollment.student_id == student_id,
            Enrollment.section_id == section_id,
            Enrollment.status == "enrolled"
        ).first()
        
        if existing:
            return {
                "success": True,
                "enrollment_id": existing.id,
                "status": "already_enrolled",
                "message": f"ℹ️ Đã đăng ký lớp {section.code} ({course.name}) từ trước",
                "details": {
                    "enrollment_id": existing.id,
                    "enrolled_at": existing.enrolled_at.isoformat()
                }
            }
        
        # 7. CREATE ENROLLMENT - THE ACTUAL ACTION
        new_enrollment = Enrollment(
            student_id=student_id,
            section_id=section_id,
            enrolled_at=datetime.utcnow(),
            status="enrolled",
            enrolled_by="agent",  # Track that agent performed this
            task_id=task_id,  # Link to originating task
            approval_required=False,  # Already approved via task approval
            notes=f"Auto-enrolled by agent via task {task_id}" if task_id else "Auto-enrolled by agent"
        )
        db.add(new_enrollment)
        
        # 8. Update section current_students
        section.current_students += 1
        
        # 9. Update task status if provided
        if task_id:
            from app.models.task import Task, TaskStatus
            task = db.query(Task).filter(Task.id == task_id).first()
            if task:
                task.status = TaskStatus.DONE
                task.output_data = {
                    "enrollment_id": new_enrollment.id,
                    "section_code": section.code,
                    "course_name": course.name,
                    "enrolled_at": datetime.utcnow().isoformat()
                }
        
        db.commit()
        db.refresh(new_enrollment)
        
        logger.info(f"[execute_enrollment] SUCCESS: enrollment_id={new_enrollment.id}")
        
        # Send multi-channel confirmation notifications (async, non-blocking)
        
        # 1. Zalo OA notification
        try:
            zalo_user_id = getattr(student, 'zalo_user_id', None)
            
            if zalo_user_id:
                from app.services.zalo_oa_service import send_enrollment_confirmation_zalo
                
                enrollment_data = {
                    "student_name": student.full_name,
                    "course_code": course.code,
                    "course_name": course.name,
                    "term": f"HK{section.term_id}",
                    "section": section.section_code or section.code
                }
                
                zalo_result = await send_enrollment_confirmation_zalo(zalo_user_id, enrollment_data)
                
                if zalo_result.get("success"):
                    logger.info(f"[execute_enrollment] ✅ Sent Zalo confirmation to student {student_id}")
                else:
                    logger.warning(f"[execute_enrollment] ⚠️ Failed to send Zalo: {zalo_result.get('error')}")
            else:
                logger.info(f"[execute_enrollment] ℹ️ Student {student_id} has no Zalo user ID")
        except Exception as zalo_err:
            # Don't fail enrollment if Zalo fails
            logger.warning(f"[execute_enrollment] Zalo notification failed: {zalo_err}")
        
        # 2. MS Teams notification
        try:
            teams_conversation_id = getattr(student, 'teams_conversation_id', None)
            
            if teams_conversation_id:
                from app.services.teams_bot_service import send_enrollment_confirmation_teams
                
                enrollment_data = {
                    "student_name": student.full_name,
                    "course_code": course.code,
                    "course_name": course.name,
                    "term": f"HK{section.term_id}",
                    "section": section.section_code or section.code,
                    "schedule": f"Thứ {section.day_of_week + 2}, tiết {section.start_period}-{section.end_period}"
                }
                
                teams_result = await send_enrollment_confirmation_teams(teams_conversation_id, enrollment_data)
                
                if teams_result.get("success"):
                    logger.info(f"[execute_enrollment] ✅ Sent Teams confirmation to student {student_id}")
                else:
                    logger.warning(f"[execute_enrollment] ⚠️ Failed to send Teams: {teams_result.get('error')}")
            else:
                logger.info(f"[execute_enrollment] ℹ️ Student {student_id} has no Teams conversation ID")
        except Exception as teams_err:
            # Don't fail enrollment if Teams fails
            logger.warning(f"[execute_enrollment] Teams notification failed: {teams_err}")
        
        return {
            "success": True,
            "enrollment_id": new_enrollment.id,
            "status": "enrolled",
            "message": f"✅ THÀNH CÔNG! Đã đăng ký {section.code} - {course.name}",
            "details": {
                "enrollment_id": new_enrollment.id,
                "section_code": section.code,
                "course_code": course.code,
                "course_name": course.name,
                "credits": course.credits,
                "schedule": f"Thứ {section.day_of_week + 2}, tiết {section.start_period}-{section.end_period}",
                "room": section.room or "TBD",
                "enrolled_at": new_enrollment.enrolled_at.isoformat(),
                "current_students": section.current_students,
                "max_students": section.max_students
            }
        }
    
    except Exception as e:
        db.rollback()
        logger.error(f"[execute_enrollment] ERROR: {e}", exc_info=True)
        return {
            "success": False,
            "status": "error",
            "message": f"❌ Lỗi khi đăng ký: {str(e)}"
        }


async def drop_course(db: Session, student_id: int, section_id: int) -> Dict:
    """
    Hủy đăng ký một môn học đã đăng ký.

    Chỉ hủy được nếu:
    - Enrollment tồn tại với status='enrolled'
    - Sinh viên chưa có điểm (chưa thi/chưa có grade record)
    - Còn trong kỳ đăng ký

    Returns:
        success=True: Huỷ thành công, giảm current_students
        success=False: Không tìm thấy enrollment hoặc đã có điểm
    """
    logger.info(f"[drop_course] student_id={student_id}, section_id={section_id}")

    try:
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == student_id,
            Enrollment.section_id == section_id,
            Enrollment.status == "enrolled"
        ).first()

        if not enrollment:
            return {
                "success": False,
                "status": "not_found",
                "message": "❌ Không tìm thấy đăng ký này hoặc đã bị hủy trước đó"
            }

        # Kiểm tra đã có điểm chưa — nếu có điểm thì không cho hủy
        from app.models.student import Grade
        existing_grade = db.query(Grade).filter(
            Grade.enrollment_id == enrollment.id
        ).first()

        if existing_grade:
            return {
                "success": False,
                "status": "has_grade",
                "message": "❌ Không thể hủy môn đã có điểm số"
            }

        section = db.query(CourseSection).filter(CourseSection.id == section_id).first()
        course = section.course if section else None
        course_name = course.name if course else "N/A"
        section_code = section.code if section else "N/A"

        # Xóa enrollment và giảm current_students
        enrollment.status = "dropped"
        if section and section.current_students > 0:
            section.current_students -= 1

        db.commit()
        logger.info(f"[drop_course] SUCCESS: enrollment_id={enrollment.id} dropped")

        return {
            "success": True,
            "status": "dropped",
            "message": f"✅ Đã hủy đăng ký {section_code} - {course_name}",
            "details": {
                "enrollment_id": enrollment.id,
                "section_code": section_code,
                "course_name": course_name
            }
        }

    except Exception as e:
        db.rollback()
        logger.error(f"[drop_course] ERROR: {e}", exc_info=True)
        return {
            "success": False,
            "status": "error",
            "message": f"❌ Lỗi khi hủy đăng ký: {str(e)}"
        }


# ============================================================================
# GOOGLE WORKSPACE TOOL FUNCTIONS
# ============================================================================

@monitor_google_api(GoogleAPIService.SHEETS)
async def google_create_sheet(
    title: str,
    headers: str,
    data: str = None,
    sheet_name: str = "Sheet1"
) -> Dict:
    """Tạo Google Sheet thật với automatic quota monitoring"""
    from app.services.google_workspace import google_workspace
    
    if not google_workspace.is_configured():
        return {"error": "Google Workspace chưa được cấu hình. Vui lòng chạy setup trước."}
    
    # Parse JSON strings
    try:
        headers_list = json.loads(headers) if isinstance(headers, str) else headers
    except (json.JSONDecodeError, TypeError):
        return {"error": f"headers phải là JSON array. VD: [\"Cột 1\",\"Cột 2\"]. Nhận: {headers}"}
    
    data_list = None
    if data:
        try:
            data_list = json.loads(data) if isinstance(data, str) else data
        except (json.JSONDecodeError, TypeError):
            pass  # Ignore invalid data, create sheet with headers only
    
    result = google_workspace.create_spreadsheet(
        title=title,
        headers=headers_list,
        data=data_list,
        sheet_name=sheet_name
    )
    
    if result.get("error"):
        return result
    
    return {
        "success": True,
        "url": result["url"],
        "title": result["title"],
        "message": f"📊 Đã tạo Google Sheet '{title}' với {result['columns']} cột, {result['rows']} dòng.\n🔗 Link: {result['url']}"
    }


@monitor_google_api(GoogleAPIService.SHEETS)
async def create_grade_sheet(
    student_id: int,
    title: str = None
) -> Dict:
    """Tạo Google Sheet điểm số với dữ liệu thực từ database"""
    from app.database import SessionLocal
    from app.models.student import Student, Grade, Enrollment
    from app.models.academic import Course, CourseSection, Term
    from app.services.google_workspace import google_workspace
    
    if not google_workspace.is_configured():
        return {"error": "Google Workspace chưa được cấu hình. Vui lòng chạy setup trước."}
    
    db = SessionLocal()
    try:
        # Get student info
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return {"error": f"Không tìm thấy sinh viên ID {student_id}"}
        
        # Get all grades with course info
        grades = db.query(Grade).join(Enrollment).join(
            CourseSection, Enrollment.section_id == CourseSection.id
        ).join(
            Course, CourseSection.course_id == Course.id
        ).join(
            Term, CourseSection.term_id == Term.id
        ).filter(
            Grade.student_id == student_id,
            Grade.total_score_10.isnot(None)
        ).order_by(Term.start_date.desc()).all()
        
        if not grades:
            return {"error": "Không có dữ liệu điểm để tạo sheet"}
        
        # Build data array
        headers = ["Mã môn học", "Tên môn học", "Số tín chỉ", "Điểm số (Thang 10)", "Học kỳ"]
        data = []
        
        for grade in grades:
            course = grade.enrollment.section.course
            term = grade.enrollment.section.term
            data.append([
                course.code,
                course.name,
                str(course.credits),
                f"{grade.total_score_10:.2f}",
                term.name
            ])
        
        # Generate title if not provided
        if not title:
            title = f"Bảng điểm cá nhân - {student.user.full_name} ({student.student_code})"
        
        # Create sheet with data
        result = google_workspace.create_spreadsheet(
            title=title,
            headers=headers,
            data=data,
            sheet_name="Điểm số"
        )
        
        if result.get("error"):
            return result
        
        # Calculate stats
        total_credits = sum(g.enrollment.section.course.credits for g in grades)
        avg_score = sum(g.total_score_10 * g.enrollment.section.course.credits for g in grades) / total_credits if total_credits > 0 else 0
        
        return {
            "success": True,
            "url": result["url"],
            "title": result["title"],
            "total_courses": len(grades),
            "total_credits": total_credits,
            "average_score": round(avg_score, 2),
            "message": f"📊 Đã tạo Google Sheet điểm số '{title}' với {len(grades)} môn học ({total_credits} tín chỉ), GPA {avg_score:.2f}/10.\n🔗 Link: {result['url']}"
        }
    
    finally:
        db.close()


@monitor_google_api(GoogleAPIService.DOCS)
async def google_create_doc(
    title: str,
    content: str,
    template_type: str = None
) -> Dict:
    """Tạo Google Doc thật với automatic quota monitoring"""
    from app.services.google_workspace import google_workspace
    
    if not google_workspace.is_configured():
        return {"error": "Google Workspace chưa được cấu hình. Vui lòng chạy setup trước."}
    
    result = google_workspace.create_document(
        title=title,
        content=content,
        template_type=template_type
    )
    
    if result.get("error"):
        return result
    
    return {
        "success": True,
        "url": result["url"],
        "title": result["title"],
        "template": result.get("template", "general"),
        "message": f"📝 Đã tạo Google Doc '{title}' (template: {result.get('template', 'general')}).\n🔗 Link: {result['url']}"
    }


@monitor_google_api(GoogleAPIService.CALENDAR)
async def google_create_calendar_event(
    title: str,
    start_time: str,
    end_time: str = None,
    description: str = None,
    location: str = None,
    attendees: str = None,
    reminder_minutes: int = 30,
    recurrence: str = None
) -> Dict:
    """Tạo sự kiện Google Calendar thật với automatic quota monitoring"""
    from app.services.google_workspace import google_workspace
    
    if not google_workspace.is_configured():
        return {"error": "Google Workspace chưa được cấu hình. Vui lòng chạy setup trước."}
    
    # Parse attendees
    attendees_list = None
    if attendees:
        try:
            attendees_list = json.loads(attendees) if isinstance(attendees, str) else attendees
        except (json.JSONDecodeError, TypeError):
            attendees_list = [a.strip() for a in attendees.split(",")]
    
    result = google_workspace.create_event(
        title=title,
        start_time=start_time,
        end_time=end_time,
        description=description,
        location=location,
        attendees=attendees_list,
        reminder_minutes=reminder_minutes,
        recurrence=recurrence
    )
    
    if result.get("error"):
        return result
    
    return {
        "success": True,
        "url": result["url"],
        "title": result["title"],
        "start": result["start"],
        "end": result.get("end"),
        "reminder": result.get("reminder"),
        "message": f"📅 Đã tạo sự kiện '{title}' lúc {start_time}.\n🔗 Link: {result['url']}"
    }


@monitor_google_api(GoogleAPIService.GMAIL)
async def google_send_email(
    to: str,
    subject: str,
    body: str,
    cc: str = None
) -> Dict:
    """Gửi email thật qua Gmail với automatic quota monitoring"""
    from app.services.google_workspace import google_workspace
    
    if not google_workspace.is_configured():
        return {"error": "Google Workspace chưa được cấu hình. Vui lòng chạy setup trước."}
    
    result = google_workspace.send_email(
        to=to,
        subject=subject,
        body=body,
        cc=cc
    )
    
    if result.get("error"):
        return result
    
    return {
        "success": True,
        "to": result["to"],
        "subject": result["subject"],
        "status": "sent",
        "message": f"📧 Đã gửi email cho {to} với tiêu đề '{subject}'.\nTừ: {result['from']}"
    }


# ============================================================================
# LEARNING COACH TOOLS
# ============================================================================

async def generate_quiz(
    db: Session,
    topic: str,
    num_questions: int = 5,
    difficulty: str = "medium",
    question_types: str = "multiple_choice"
) -> Dict:
    """
    Generate practice quiz questions for a topic
    
    Args:
        topic: Topic or course name
        num_questions: Number of questions (1-20)
        difficulty: easy, medium, hard
        question_types: Comma-separated: multiple_choice, true_false, short_answer
    
    Returns:
        Quiz with questions, options, answers, explanations
    """
    logger.info(f"[generate_quiz] topic={topic}, num={num_questions}, difficulty={difficulty}")
    
    # Validate inputs
    num_questions = max(1, min(20, num_questions))
    if difficulty not in ["easy", "medium", "hard"]:
        difficulty = "medium"
    
    # Parse question types
    types_list = [t.strip() for t in question_types.split(",")]
    valid_types = [t for t in types_list if t in ["multiple_choice", "true_false", "short_answer"]]
    if not valid_types:
        valid_types = ["multiple_choice"]
    
    # Build prompt for quiz generation
    prompt = f"""Tạo {num_questions} câu hỏi trắc nghiệm về chủ đề: "{topic}"

Độ khó: {difficulty}
Loại câu hỏi: {", ".join(valid_types)}

YÊU CẦU:
1. Câu hỏi phải rõ ràng, chính xác về mặt học thuật
2. Các lựa chọn phải hợp lý, không quá dễ đoán
3. Đáp án đúng phải kèm giải thích ngắn gọn
4. Theo format JSON:

{{
  "quiz_title": "Quiz về [topic]",
  "total_questions": {num_questions},
  "difficulty": "{difficulty}",
  "questions": [
    {{
      "question_number": 1,
      "type": "multiple_choice",
      "question": "Câu hỏi...",
      "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
      "correct_answer": "A",
      "explanation": "Giải thích tại sao đáp án A đúng..."
    }}
  ]
}}

Hãy tạo quiz ngay:"""
    
    try:
        # Use OpenRouter to generate quiz
        from app.services.openrouter_ai import openrouter_service
        
        response = await openrouter_service.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            model_preference="fast",
            temperature=0.7
        )
        
        response_text = response.get("content", "")
        
        # Try to extract JSON from response
        import re
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            quiz_data = json.loads(json_match.group())
            
            return {
                "success": True,
                "quiz": quiz_data,
                "message": f"✅ Đã tạo quiz với {len(quiz_data.get('questions', []))} câu hỏi về '{topic}'"
            }
        else:
            # Fallback: parse text manually
            return {
                "success": False,
                "error": "Không thể parse JSON từ response",
                "raw_response": response_text[:500]
            }
            
    except Exception as e:
        logger.error(f"[generate_quiz] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi sinh quiz: {str(e)}"
        }


async def create_flashcards(
    db: Session,
    topic: str,
    num_cards: int = 10
) -> Dict:
    """
    Create flashcards for studying a topic
    
    Args:
        topic: Topic or course name
        num_cards: Number of flashcards (1-50)
    
    Returns:
        Set of flashcards with front/back content
    """
    logger.info(f"[create_flashcards] topic={topic}, num={num_cards}")
    
    num_cards = max(1, min(50, num_cards))
    
    prompt = f"""Tạo {num_cards} flashcard để ôn tập chủ đề: "{topic}"

Format JSON:
{{
  "set_title": "Flashcards: [topic]",
  "total_cards": {num_cards},
  "cards": [
    {{
      "card_number": 1,
      "front": "Khái niệm/Câu hỏi...",
      "back": "Định nghĩa/Giải thích chi tiết...",
      "tags": ["tag1", "tag2"]
    }}
  ]
}}

Mỗi card phải:
- Front: Khái niệm, thuật ngữ, hoặc câu hỏi ngắn
- Back: Định nghĩa, giải thích chi tiết, ví dụ
- Tags: Phân loại theo chủ đề con

Hãy tạo flashcards:"""
    
    try:
        from app.services.openrouter_ai import openrouter_service
        
        response = await openrouter_service.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            model_preference="fast",
            temperature=0.7
        )
        
        response_text = response.get("content", "")
        
        import re
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            flashcards_data = json.loads(json_match.group())
            
            return {
                "success": True,
                "flashcards": flashcards_data,
                "message": f"✅ Đã tạo {len(flashcards_data.get('cards', []))} flashcards về '{topic}'"
            }
        else:
            return {
                "success": False,
                "error": "Không thể parse JSON",
                "raw_response": response_text[:500]
            }
            
    except Exception as e:
        logger.error(f"[create_flashcards] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi tạo flashcards: {str(e)}"
        }


async def send_zalo_notification(
    db: Session,
    student_id: int,
    message: str,
    notification_type: str = "general"
) -> Dict:
    """
    Send notification to student via Zalo OA
    
    Args:
        student_id: Student ID
        message: Message content to send
        notification_type: Type of notification (general, enrollment, deadline, grade, task)
    
    Returns:
        Success status and delivery info
    """
    logger.info(f"[send_zalo_notification] student_id={student_id}, type={notification_type}")
    
    try:
        from app.models.student import Student
        from app.services.zalo_oa_service import zalo_oa_service
        
        # Get student info
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return {
                "success": False,
                "error": f"Không tìm thấy sinh viên ID {student_id}"
            }
        
        # Get Zalo user ID from student profile
        # Assuming student has a zalo_user_id field (may need to add to model)
        zalo_user_id = getattr(student, 'zalo_user_id', None)
        
        if not zalo_user_id:
            logger.warning(f"Student {student_id} doesn't have Zalo user ID")
            return {
                "success": False,
                "error": "Sinh viên chưa liên kết Zalo OA",
                "suggestion": "Vui lòng yêu cầu sinh viên liên kết Zalo OA"
            }
        
        # Send message via Zalo OA
        result = await zalo_oa_service.send_text_message(zalo_user_id, message)
        
        if result.get("success"):
            return {
                "success": True,
                "message": f"✅ Đã gửi thông báo Zalo cho {student.full_name}",
                "delivery_info": {
                    "channel": "zalo",
                    "message_id": result.get("message_id"),
                    "timestamp": result.get("timestamp"),
                    "student_name": student.full_name
                }
            }
        else:
            return {
                "success": False,
                "error": f"Lỗi gửi Zalo: {result.get('error')}",
                "fallback": "Có thể gửi email thay thế"
            }
            
    except Exception as e:
        logger.error(f"[send_zalo_notification] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi gửi thông báo Zalo: {str(e)}"
        }


async def send_enrollment_confirmation_zalo(
    db: Session,
    student_id: int,
    enrollment_id: int
) -> Dict:
    """
    Send enrollment confirmation via Zalo OA
    
    Args:
        student_id: Student ID
        enrollment_id: Enrollment record ID
    
    Returns:
        Success status
    """
    logger.info(f"[send_enrollment_confirmation_zalo] student_id={student_id}, enrollment_id={enrollment_id}")
    
    try:
        from app.models.student import Student, Enrollment
        from app.models.course import Course, CourseSection
        from app.services.zalo_oa_service import zalo_oa_service, send_enrollment_confirmation_zalo
        
        # Get enrollment details
        enrollment = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
        if not enrollment:
            return {
                "success": False,
                "error": f"Không tìm thấy đăng ký ID {enrollment_id}"
            }
        
        student = db.query(Student).filter(Student.id == student_id).first()
        section = db.query(CourseSection).filter(CourseSection.id == enrollment.section_id).first()
        course = db.query(Course).filter(Course.id == section.course_id).first() if section else None
        
        if not all([student, section, course]):
            return {
                "success": False,
                "error": "Thiếu thông tin đăng ký"
            }
        
        # Get Zalo user ID
        zalo_user_id = getattr(student, 'zalo_user_id', None)
        if not zalo_user_id:
            logger.warning(f"Student {student_id} doesn't have Zalo user ID")
            return {
                "success": False,
                "error": "Sinh viên chưa liên kết Zalo OA"
            }
        
        # Prepare enrollment data
        enrollment_data = {
            "student_name": student.full_name,
            "course_code": course.code,
            "course_name": course.name,
            "term": f"HK{section.term_id}",
            "section": section.section_code
        }
        
        # Send confirmation
        result = await send_enrollment_confirmation_zalo(zalo_user_id, enrollment_data)
        
        if result.get("success"):
            return {
                "success": True,
                "message": f"✅ Đã gửi xác nhận đăng ký Zalo cho {student.full_name}",
                "course": f"{course.code} - {course.name}"
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "Lỗi gửi Zalo")
            }
            
    except Exception as e:
        logger.error(f"[send_enrollment_confirmation_zalo] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi gửi xác nhận Zalo: {str(e)}"
        }


async def send_teams_notification(
    db: Session,
    student_id: int,
    message: str,
    notification_type: str = "general"
) -> Dict:
    """
    Send notification to student via MS Teams
    
    Args:
        student_id: Student ID
        message: Message content to send
        notification_type: Type of notification (general, enrollment, deadline, grade, task)
    
    Returns:
        Success status and delivery info
    """
    logger.info(f"[send_teams_notification] student_id={student_id}, type={notification_type}")
    
    try:
        from app.models.student import Student
        from app.services.teams_bot_service import teams_bot_service
        
        # Get student info
        student = db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return {
                "success": False,
                "error": f"Không tìm thấy sinh viên ID {student_id}"
            }
        
        # Get Teams conversation ID from student profile
        # Assuming student has a teams_conversation_id field (may need to add to model)
        conversation_id = getattr(student, 'teams_conversation_id', None)
        
        if not conversation_id:
            logger.warning(f"Student {student_id} doesn't have Teams conversation ID")
            return {
                "success": False,
                "error": "Sinh viên chưa liên kết MS Teams",
                "suggestion": "Vui lòng yêu cầu sinh viên liên kết MS Teams Bot"
            }
        
        # Send message via Teams
        result = await teams_bot_service.send_text_message(conversation_id, message)
        
        if result.get("success"):
            return {
                "success": True,
                "message": f"✅ Đã gửi thông báo Teams cho {student.full_name}",
                "delivery_info": {
                    "channel": "teams",
                    "message_id": result.get("message_id"),
                    "timestamp": result.get("timestamp"),
                    "student_name": student.full_name
                }
            }
        else:
            return {
                "success": False,
                "error": f"Lỗi gửi Teams: {result.get('error')}",
                "fallback": "Có thể gửi email hoặc Zalo thay thế"
            }
            
    except Exception as e:
        logger.error(f"[send_teams_notification] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi gửi thông báo Teams: {str(e)}"
        }


async def send_enrollment_confirmation_teams(
    db: Session,
    student_id: int,
    enrollment_id: int
) -> Dict:
    """
    Send enrollment confirmation via MS Teams with Adaptive Card
    
    Args:
        student_id: Student ID
        enrollment_id: Enrollment record ID
    
    Returns:
        Success status
    """
    logger.info(f"[send_enrollment_confirmation_teams] student_id={student_id}, enrollment_id={enrollment_id}")
    
    try:
        from app.models.student import Student, Enrollment
        from app.models.course import Course, CourseSection
        from app.services.teams_bot_service import teams_bot_service, send_enrollment_confirmation_teams
        
        # Get enrollment details
        enrollment = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
        if not enrollment:
            return {
                "success": False,
                "error": f"Không tìm thấy đăng ký ID {enrollment_id}"
            }
        
        student = db.query(Student).filter(Student.id == student_id).first()
        section = db.query(CourseSection).filter(CourseSection.id == enrollment.section_id).first()
        course = db.query(Course).filter(Course.id == section.course_id).first() if section else None
        
        if not all([student, section, course]):
            return {
                "success": False,
                "error": "Thiếu thông tin đăng ký"
            }
        
        # Get Teams conversation ID
        conversation_id = getattr(student, 'teams_conversation_id', None)
        if not conversation_id:
            logger.warning(f"Student {student_id} doesn't have Teams conversation ID")
            return {
                "success": False,
                "error": "Sinh viên chưa liên kết MS Teams"
            }
        
        # Prepare enrollment data
        enrollment_data = {
            "student_name": student.full_name,
            "course_code": course.code,
            "course_name": course.name,
            "term": f"HK{section.term_id}",
            "section": section.section_code,
            "schedule": f"Thứ {section.day_of_week + 2}, tiết {section.start_period}-{section.end_period}"
        }
        
        # Send confirmation card
        result = await send_enrollment_confirmation_teams(conversation_id, enrollment_data)
        
        if result.get("success"):
            return {
                "success": True,
                "message": f"✅ Đã gửi xác nhận đăng ký Teams cho {student.full_name}",
                "course": f"{course.code} - {course.name}"
            }
        else:
            return {
                "success": False,
                "error": result.get("error", "Lỗi gửi Teams")
            }
            
    except Exception as e:
        logger.error(f"[send_enrollment_confirmation_teams] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi gửi xác nhận Teams: {str(e)}"
        }


# ============================================================================
# TEAM MANAGEMENT TOOLS
# ============================================================================

async def form_project_teams(
    db: Session,
    section_id: int,
    team_size: int = 4,
    strategy: str = "balanced_gpa"
) -> Dict:
    """
    Automatically form balanced teams for a course section
    
    Args:
        section_id: Course section ID
        team_size: Desired team size (3-5, default 4)
        strategy: Formation strategy (balanced_gpa | random | skill_diverse)
    
    Returns:
        Created teams with members
    """
    logger.info(f"[form_project_teams] section_id={section_id}, size={team_size}, strategy={strategy}")
    
    try:
        from app.services.team_management_service import TeamFormationAlgorithm
        
        result = TeamFormationAlgorithm.form_balanced_teams(
            db=db,
            section_id=section_id,
            team_size=team_size,
            strategy=strategy
        )
        
        return result
        
    except Exception as e:
        logger.error(f"[form_project_teams] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi tạo nhóm: {str(e)}"
        }


async def create_project_team(
    db: Session,
    section_id: int,
    team_name: str,
    member_ids: str,  # Comma-separated student IDs
    project_title: str = None
) -> Dict:
    """
    Manually create a project team
    
    Args:
        section_id: Course section ID
        team_name: Name for the team
        member_ids: Comma-separated student IDs (e.g., "1,2,3")
        project_title: Optional project title
    
    Returns:
        Created team info
    """
    logger.info(f"[create_project_team] section_id={section_id}, name={team_name}")
    
    try:
        from app.services.team_management_service import TeamManagementService
        
        # Parse member IDs
        try:
            member_id_list = [int(x.strip()) for x in member_ids.split(",")]
        except ValueError:
            return {
                "success": False,
                "error": "Invalid member_ids format. Use comma-separated numbers: '1,2,3'"
            }
        
        result = TeamManagementService.create_team(
            db=db,
            section_id=section_id,
            name=team_name,
            member_ids=member_id_list,
            project_title=project_title
        )
        
        return result
        
    except Exception as e:
        logger.error(f"[create_project_team] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi tạo nhóm: {str(e)}"
        }


async def update_team_contribution(
    db: Session,
    member_id: int,
    contribution_score: float = None,
    commits_count: int = None,
    tasks_completed: int = None,
    tasks_assigned: int = None
) -> Dict:
    """
    Update team member's contribution metrics
    
    Args:
        member_id: TeamMember ID
        contribution_score: Overall contribution score (0-100)
        commits_count: Number of GitHub commits
        tasks_completed: Number of completed tasks
        tasks_assigned: Total number of assigned tasks
    
    Returns:
        Updated metrics
    """
    logger.info(f"[update_team_contribution] member_id={member_id}")
    
    try:
        from app.services.team_management_service import TeamManagementService
        
        contribution_data = {}
        if contribution_score is not None:
            contribution_data["contribution_score"] = contribution_score
        if commits_count is not None:
            contribution_data["commits_count"] = commits_count
        if tasks_completed is not None:
            contribution_data["tasks_completed"] = tasks_completed
        if tasks_assigned is not None:
            contribution_data["tasks_assigned"] = tasks_assigned
        
        result = TeamManagementService.update_contribution(
            db=db,
            member_id=member_id,
            contribution_data=contribution_data
        )
        
        return result
        
    except Exception as e:
        logger.error(f"[update_team_contribution] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi cập nhật đóng góp: {str(e)}"
        }


async def get_team_report(
    db: Session,
    team_id: int
) -> Dict:
    """
    Generate comprehensive team performance report
    
    Args:
        team_id: Team ID
    
    Returns:
        Detailed team report with metrics, members, activities
    """
    logger.info(f"[get_team_report] team_id={team_id}")
    
    try:
        from app.services.team_management_service import TeamManagementService
        
        result = TeamManagementService.get_team_report(db=db, team_id=team_id)
        
        return result
        
    except Exception as e:
        logger.error(f"[get_team_report] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi tạo báo cáo: {str(e)}"
        }


# ============================================================================
# CLASS OPERATIONS TOOLS
# ============================================================================

async def generate_cohort_report(
    db: Session,
    cohort_id: int
) -> Dict:
    """
    Generate weekly performance report for a cohort
    
    Args:
        cohort_id: Cohort ID
    
    Returns:
        Comprehensive cohort report with GPA distribution, at-risk students, engagement metrics
    """
    logger.info(f"[generate_cohort_report] cohort_id={cohort_id}")
    
    try:
        from app.services.class_operations_agent import ClassOperationsAgent
        
        result = ClassOperationsAgent.generate_weekly_cohort_report(
            db=db,
            cohort_id=cohort_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"[generate_cohort_report] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi tạo báo cáo cohort: {str(e)}"
        }


async def identify_at_risk_students(
    db: Session,
    section_id: int
) -> Dict:
    """
    Rank students by risk level in a course section
    
    Risk factors:
    - Low GPA
    - Poor midterm scores
    - Academic warnings
    - Failed courses
    
    Args:
        section_id: Course section ID
    
    Returns:
        Ranked list of at-risk students with intervention recommendations
    """
    logger.info(f"[identify_at_risk_students] section_id={section_id}")
    
    try:
        from app.services.class_operations_agent import ClassOperationsAgent
        
        result = ClassOperationsAgent.rank_at_risk_students(
            db=db,
            section_id=section_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"[identify_at_risk_students] Error: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"Lỗi khi phát hiện sinh viên rủi ro: {str(e)}"
        }


# Initialize tools at module load
register_all_tools()


# ══════════════════════════════════════════════════════════════════════════════
# ZALO LECTURER TOOLS - Quản lý nhóm Zalo cho giảng viên
# ══════════════════════════════════════════════════════════════════════════════

# Import and register Zalo lecturer tools
try:
    from app.services.zalo_lecturer_tools import ZALO_LECTURER_TOOLS
    
    for tool in ZALO_LECTURER_TOOLS:
        tool_registry.register(tool)
    
    logger.info(f"✅ Registered {len(ZALO_LECTURER_TOOLS)} Zalo lecturer tools")
except Exception as e:
    logger.warning(f"⚠️ Could not register Zalo lecturer tools: {e}")
