"""
Multi-Agent System for Educational AI
Router Agent orchestrates specialized agents based on user intent
Enhanced with ReAct pattern and tool calling capabilities
"""
import json
import re
import logging
import unicodedata
from typing import Optional, List, Dict
from enum import Enum

from app.config import settings
from app.services.rag_service import rag_service
from app.services.openrouter_ai import openrouter_service
from app.agents.langgraph_react_agent import ReActAgent
from app.services.agent_tools import (
    tool_registry,
    ToolCategory,
    generate_registration_options,
    create_task,
)
from app.agents.planning_agent import PlanningAgent
from app.services.context_builder import context_builder, AgentContext
from app.services.semantic_router import get_semantic_router

logger = logging.getLogger(__name__)


class AgentType(Enum):
    """Types of specialized agents"""
    RAG = "rag"  # Document retrieval and Q&A
    ACADEMIC = "academic"  # Course registration, curriculum
    ANALYTICS = "analytics"  # Grade analysis, risk prediction
    SCHEDULE = "schedule"  # Timetable optimization
    GENERAL = "general"  # General conversation
    CONTENT = "content"  # Lesson and material design
    ASSESSMENT = "assessment"  # Quiz/exam generation
    CLASS_INSIGHTS = "class_insights"  # Cohort performance insights
    ZALO_AGENT = "zalo_agent"  # Zalo group management for lecturers

SYSTEM_PROFILE: Dict[str, str] = {
    "type": "orchestrator",
    "display_name": "DNU-NeuroCore",
    "title": "Central Orchestrator Agent",
    "avatar": "🧠",
    "description": "Điều phối toàn bộ DNU-AIMAS và chọn đúng chuyên gia FIT để phản hồi."
}

FIT_EDUCHAT_PROFILE = {
    "type": AgentType.ACADEMIC.value,
    "display_name": "FIT-EduChat",
    "title": "Q&A and Advisory Agent",
    "avatar": "💬",
    "description": "Tư vấn CTĐT, đăng ký môn và giải đáp câu hỏi học tập."
}

AGENT_PROFILES: Dict[AgentType, Dict[str, str]] = {
    AgentType.RAG: {
        "type": AgentType.RAG.value,
        "display_name": "FIT-KnowBase",
        "title": "RAG Knowledge Agent",
        "avatar": "📘",
        "description": "Phân tích giáo trình, đề cương và tài liệu đã upload bằng RAG."
    },
    AgentType.ACADEMIC: FIT_EDUCHAT_PROFILE,
    AgentType.ANALYTICS: {
        "type": AgentType.ANALYTICS.value,
        "display_name": "FIT-GradeSense",
        "title": "Academic Analysis Agent",
        "avatar": "📊",
        "description": "Theo dõi GPA, nhận diện rủi ro và đề xuất cải thiện học tập."
    },
    AgentType.SCHEDULE: {
        "type": AgentType.SCHEDULE.value,
        "display_name": "FIT-Chronos",
        "title": "Schedule Management Agent",
        "avatar": "⏱️",
        "description": "Tối ưu thời khóa biểu, cân bằng tải học và tránh trùng lịch."
    },
    AgentType.GENERAL: FIT_EDUCHAT_PROFILE,
    AgentType.CONTENT: {
        "type": AgentType.CONTENT.value,
        "display_name": "FIT-LessonForge",
        "title": "Lesson Design Agent",
        "avatar": "🧩",
        "description": "Phác thảo bài giảng, slide và hoạt động học tập cho giảng viên."
    },
    AgentType.ASSESSMENT: {
        "type": AgentType.ASSESSMENT.value,
        "display_name": "FIT-AssessmentLab",
        "title": "Assessment Design Agent",
        "avatar": "📝",
        "description": "Tạo đề kiểm tra, ngân hàng câu hỏi và rubric chấm cho giảng viên."
    },
    AgentType.CLASS_INSIGHTS: {
        "type": AgentType.CLASS_INSIGHTS.value,
        "display_name": "FIT-ClassPulse",
        "title": "Class Insights Agent",
        "avatar": "📈",
        "description": "Phân tích dữ liệu lớp học, điểm số và gợi ý can thiệp kịp thời."
    },
}

AGENT_DESCRIPTIONS: Dict[AgentType, str] = {
    AgentType.RAG: "Câu hỏi về tài liệu, giáo trình, đề cương đã upload",
    AgentType.ACADEMIC: "Tư vấn đăng ký môn, chương trình đào tạo, quy chế học vụ",
    AgentType.ANALYTICS: "Phân tích điểm số, GPA, dự đoán rủi ro và đề xuất cải thiện",
    AgentType.SCHEDULE: "Tư vấn thời khóa biểu, tối ưu lịch học",
    AgentType.GENERAL: "Trò chuyện chung và hỗ trợ tổng quát",
    AgentType.CONTENT: "Thiết kế nội dung bài giảng, hoạt động trên lớp, slide",
    AgentType.ASSESSMENT: "Xây dựng câu hỏi, đề kiểm tra, rubric đánh giá",
    AgentType.CLASS_INSIGHTS: "Theo dõi hiệu quả lớp học, phát hiện nhóm sinh viên cần hỗ trợ",
    AgentType.ZALO_AGENT: "Tạo nhóm Zalo, quản lý nhóm, gửi tin nhắn, nhắc lịch tự động",
}

# ============================================================================
# TOOL ALLOWLISTS — Cô lập tool theo từng agent để tránh cross-contamination
# ============================================================================

# ContentAgent: thiết kế bài giảng + Zalo communication
_CONTENT_TOOL_NAMES = {
    'rag_search_documents',
    'list_zalo_groups', 'send_zalo_group_message', 'get_zalo_group_info', 'schedule_zalo_reminder',
    'google_create_doc', 'google_create_sheet', 'google_create_presentation',
    'generate_quiz', 'create_flashcards',
}

# AssessmentAgent: tạo đề thi, rubric
_ASSESSMENT_TOOL_NAMES = {
    'rag_search_documents',
    'generate_quiz', 'create_flashcards',
    'google_create_doc', 'google_create_sheet',
}

# ClassInsightsAgent: phân tích lớp học (lecturer)
_CLASS_INSIGHTS_TOOL_NAMES = {
    'query_student_grades', 'query_student_info',
    'analyze_grade_trend', 'calculate_gpa_prediction',
    'google_create_sheet', 'google_create_doc',
    'list_zalo_groups', 'send_zalo_group_message',  # Gửi cảnh báo qua Zalo
}

# AcademicAgent: cố vấn học vụ sinh viên (đăng ký, CTĐT, tư vấn)
_ACADEMIC_TOOL_NAMES = {
    'query_available_courses', 'query_student_schedule', 'query_student_info',
    'query_student_grades', 'rag_search_documents', 'calculate_credits_remaining',
    'degree_audit_check_progress', 'degree_audit_get_eligible_courses',
    'generate_registration_options', 'execute_enrollment', 'drop_course',
    'manage_goals', 'manage_plans', 'queue_action', 'create_task',
    'create_grade_sheet', 'google_create_sheet', 'google_create_doc',
    'google_create_calendar_event', 'google_send_email',
    'generate_quiz', 'create_flashcards',
    'send_zalo_notification', 'send_enrollment_confirmation_zalo',
    'send_teams_notification', 'send_enrollment_confirmation_teams',
    'web_search_duckduckgo',
}

# AnalyticsAgent: phân tích điểm, GPA, rủi ro (read-only + calculation)
# Không include execute_enrollment hay generate_registration_options
_ANALYTICS_TOOL_NAMES = {
    'query_student_grades', 'query_student_info', 'query_student_schedule',
    'calculate_gpa_prediction', 'predict_course_outcome', 'analyze_grade_trend', 'calculate_credits_remaining',
    'degree_audit_check_progress', 'rag_search_documents',
    'manage_goals', 'create_task',
    'create_grade_sheet', 'google_create_sheet', 'google_create_doc', 'google_send_email',
}

# ScheduleAgent: tối ưu lịch học (chỉ cần query + calendar tools)
_SCHEDULE_TOOL_NAMES = {
    'query_student_schedule', 'query_available_courses',
    'google_create_sheet', 'google_create_doc', 'google_create_calendar_event', 'google_send_email',
    'web_search_duckduckgo',
}

# GeneralAgent: Trả lời chung và tra cứu web
_GENERAL_TOOL_NAMES = {
    'web_search_duckduckgo', 'rag_search_documents', 'huggingface_search_models',
    'manage_goals', 'manage_plans', 'create_task', 'queue_action',
}


def _build_personalization_context(context: dict) -> str:
    """
    Build a personalization block (goals + memory + summary) for any agent prompt.
    Uses ContextBuilder for consistency across all agents.
    """
    # Convert dict to AgentContext
    agent_context = context_builder.extract_from_dict(context)
    
    # Format using ContextBuilder (this ensures consistency)
    formatted = context_builder.format_context_for_prompt(
        agent_context,
        include_goals=True,
        include_memory=True,
        include_summary=True,
        include_history=True
    )
    
    return formatted


class RouterAgent:
    """Main router agent that analyzes intent and routes to specialized agents"""
    
    # Keywords for quick classification without LLM
    # Mở rộng tối đa để hầu hết queries đi qua keyword route (tránh LLM routing call)
    KEYWORD_PATTERNS = {
        AgentType.RAG: [
            'tài liệu', 'giáo trình', 'đề cương', 'upload', 'file', 'pdf', 'docx',
            'quy chế', 'quy định', 'thông báo', 'thông tư', 'nghị quyết', 'nội quy',
            'học bổng', 'miễn giảm', 'chính sách', 'quy trình', 'hướng dẫn',
        ],
        AgentType.ACADEMIC: [
            'đăng ký môn', 'học phần', 'tín chỉ', 'chương trình đào tạo', 'ctđt',
            'tiên quyết', 'lộ trình', 'đăng ký', 'hủy môn', 'rút môn', 'xét tốt nghiệp',
            'tốt nghiệp', 'thiếu môn', 'còn thiếu', 'học thêm', 'môn học', 'khung ctđt',
            'điều kiện đăng ký', 'bảo lưu', 'thôi học', 'chuyển ngành',
            # Follow-up / selection keywords
            'phương án', 'chọn phương án', 'lựa chọn', 'tôi chọn', 'chọn a', 'chọn b',
            'đồng ý đăng ký', 'xác nhận đăng ký', 'tiến hành đăng ký', 'đăng ký ngay',
        ],
        AgentType.ANALYTICS: [
            'gpa', 'điểm', 'kết quả học tập', 'phân tích', 'cảnh báo', 'nguy cơ',
            'xếp loại', 'bảng điểm', 'điểm số', 'điểm thi', 'điểm giữa kỳ',
            'điểm cuối kỳ', 'điểm tổng kết', 'học lực', 'dự đoán', 'xu hướng',
            'kết quả', 'trượt môn', 'nợ môn', 'qua môn', 'rớt',
        ],
        AgentType.SCHEDULE: [
            'lịch học', 'thời khóa biểu', 'tkb', 'sắp xếp lịch', 'trùng lịch',
            'lịch thi', 'lịch tuần', 'lịch hôm nay', 'hôm nay học', 'ngày mai học',
            'buổi học', 'ca học', 'phòng học', 'học hôm nay', 'thứ mấy',
        ],
        AgentType.CONTENT: [
            'bài giảng', 'slide', 'nội dung', 'thiết kế', 'hoạt động',
            'giáo án', 'soạn bài', 'soạn giáo án', 'tạo bài', 'học liệu', 'tài nguyên dạy học',
            # Zalo keywords for lecturers
            'zalo', 'nhóm zalo', 'group zalo', 'danh sách nhóm', 'list nhóm',
            'gửi tin nhắn', 'gửi thông báo', 'nhắc nhở', 'reminder', 'thông báo nhóm',
            'tin nhắn nhóm', 'chat nhóm', 'nhóm chat', 'lên lịch nhắc',
        ],
        AgentType.ASSESSMENT: [
            'đề thi', 'kiểm tra', 'câu hỏi', 'rubric', 'đánh giá', 'chấm điểm',
            'trắc nghiệm', 'tự luận', 'bài thi', 'bộ đề', 'ngân hàng câu hỏi',
        ],
        AgentType.CLASS_INSIGHTS: [
            'lớp học', 'báo cáo lớp', 'hiệu quả', 'tham gia', 'tương tác',
            'sinh viên yếu', 'sinh viên cảnh báo', 'cohort', 'thống kê lớp',
            'sinh viên cần hỗ trợ', 'sinh vien can ho tro', 'nhóm sinh viên cần hỗ trợ',
        ],
        AgentType.ZALO_AGENT: [
            'tạo nhóm', 'tao nhom', 'zalo', 'group', 'nhóm zalo',
            'thêm sinh viên', 'them sinh vien', 'lịch nhóm', 'lich nhom',
            'deadline nhóm', 'sự kiện nhóm', 'nhắc nhở', 'reminder',
            'gửi tin nhắn', 'gui tin nhan', 'tin nhắn nhóm',
        ],
        AgentType.GENERAL: [
            'xin chào', 'xin chao', 'chào', 'chao',
            'cảm ơn', 'cam on', 'hẹn gặp lại', 'hen gap lai',
            'tôi cần hỗ trợ', 'toi can ho tro',
        ],
    }
    
    def __init__(self, available_agents: List[AgentType]):
        self.service = openrouter_service
        self.available_agents = available_agents
        self._normalized_keyword_patterns: Dict[AgentType, List[str]] = {
            agent: [self._normalize_for_keyword_match(keyword) for keyword in keywords]
            for agent, keywords in self.KEYWORD_PATTERNS.items()
        }
        # Initialize semantic router for intelligent routing
        self.semantic_router = get_semantic_router(AgentType)

    @staticmethod
    def _normalize_for_keyword_match(text: str) -> str:
        """Normalize Vietnamese text for accent-insensitive keyword matching."""
        lowered = text.lower().strip()
        lowered = lowered.replace("đ", "d")
        decomposed = unicodedata.normalize("NFD", lowered)
        no_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
        return re.sub(r"\s+", " ", no_accents)
    
    def _keyword_classify(self, message: str) -> Optional[AgentType]:
        """Quick classification based on keywords"""
        message_normalized = self._normalize_for_keyword_match(message)
        scores = {agent: 0 for agent in self.available_agents}
        specificity_scores = {agent: 0 for agent in self.available_agents}
        
        for agent, keywords in self._normalized_keyword_patterns.items():
            if agent not in self.available_agents:
                continue
            for keyword in keywords:
                if keyword in message_normalized:
                    scores[agent] += 1
                    specificity_scores[agent] += len(keyword)
        
        # Find agent with highest score
        max_score = max(scores.values())
        if max_score >= 1:  # 1 keyword match đủ để route nhanh (giảm latency)
            candidates = [agent for agent, score in scores.items() if score == max_score]
            if len(candidates) == 1:
                selected = candidates[0]
                logger.debug(f"Keyword classification: {selected.value} (score: {max_score})")
                return selected

            # Tie-break: prefer agent with more specific matched keyword coverage.
            best_specificity = max(specificity_scores[agent] for agent in candidates)
            specific_candidates = [
                agent for agent in candidates if specificity_scores[agent] == best_specificity
            ]

            selected = specific_candidates[0]
            logger.debug(
                "Keyword classification tie-break: %s (score=%s, specificity=%s)",
                selected.value,
                max_score,
                best_specificity,
            )
            return selected
        
        return None
    
    async def classify_intent(self, message: str, context: dict) -> AgentType:
        """
        Classify user intent to route to appropriate agent
        Now uses 3-tier approach: keyword → semantic → LLM fallback
        """
        
        # Tier 1: Try keyword-based classification first (fastest, no computation)
        keyword_result = self._keyword_classify(message)
        if keyword_result:
            logger.info(f"Routing via keywords: {keyword_result.value}")
            return keyword_result
        
        # Tier 2: Try semantic similarity routing (fast, accurate)
        if self.semantic_router:
            semantic_result, confidence = self.semantic_router.route(
                message, 
                self.available_agents,
                threshold=0.55  # Require 55% similarity
            )
            if semantic_result:
                logger.info(f"Routing via semantics: {semantic_result.value} (confidence: {confidence:.3f})")
                return semantic_result
        
        # Tier 3: Fall back to LLM classification (slowest but most flexible)
        logger.info("Falling back to LLM for routing")
        options_text = "\n".join(
            f"{idx}. {agent.name} - {AGENT_DESCRIPTIONS.get(agent, agent.value)}"
            for idx, agent in enumerate(self.available_agents, 1)
        )
        allowed_tokens = ", ".join(agent.name for agent in self.available_agents)
        prompt = f"""Phân tích câu hỏi của người dùng và xác định loại agent phù hợp nhất.

Câu hỏi: "{message}"

Các loại agent khả dụng:
{options_text}

Chỉ trả lời MỘT từ duy nhất trong: {allowed_tokens}
Không giải thích, chỉ trả lời tên agent."""
        
        try:
            response = await self.service.generate_content(prompt)
            intent = response.strip().upper().replace('"', '').replace("'", "")
            
            # Try to match response to agent
            for agent in self.available_agents:
                if agent.name == intent or agent.value.upper() == intent:
                    logger.debug(f"LLM classification: {agent.value}")
                    return agent
            
            # Check if response contains agent name
            for agent in self.available_agents:
                if agent.name in intent or agent.value.upper() in intent:
                    logger.debug(f"LLM partial match: {agent.value}")
                    return agent
            
            logger.warning(f"Could not parse LLM response: '{intent}', defaulting to GENERAL")
            return AgentType.GENERAL if AgentType.GENERAL in self.available_agents else self.available_agents[0]
            
        except Exception as e:
            logger.error(f"Error classifying intent: {e}")
            return AgentType.GENERAL if AgentType.GENERAL in self.available_agents else self.available_agents[0]

class RAGAgent:
    """Specialized agent for document-based Q&A using RAG"""
    
    def __init__(self):
        self.service = openrouter_service
    
    @staticmethod
    def _strict_rag_rules() -> str:
        """Strict RAG rules for citations"""
        return (
            "Quy tắc nghiêm ngặt:\n"
            "1. Ưu tiên sử dụng thông tin từ phần 'Thông tin từ tài liệu'.\n"
            "2. Mỗi ý từ tài liệu phải dẫn nguồn theo dạng [Đoạn X].\n"
            "3. Nếu thông tin không có trong tài liệu, có thể bổ sung từ kiến thức chung nhưng phải nói rõ.\n"
            "4. Giữ nguyên thuật ngữ gốc trong tài liệu nếu có.\n"
            "5. Trả lời đầy đủ, chính xác, dễ hiểu."
        )
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> str:
        """Answer questions using RAG from uploaded documents"""
        
        # Search relevant documents
        relevant_docs = rag_service.search_similar(message, top_k=5, min_similarity=0.3)
        
        has_docs = bool(relevant_docs)
        
        if has_docs:
            # Build context from documents with proper formatting
            doc_context = "Thông tin từ tài liệu:\n\n"
            for i, doc in enumerate(relevant_docs, 1):
                metadata = doc.get('metadata', {})
                title = metadata.get('title', f"Tài liệu {metadata.get('document_id', i)}")
                similarity = doc.get('similarity', 0)
                doc_context += f"[Đoạn {i}] ({title}, độ phù hợp: {similarity:.0%}):\n{doc['text']}\n\n"
            
            rag_rules = self._strict_rag_rules()
            
            prompt = f"""{doc_context}

{rag_rules}

Dựa trên thông tin trên, hãy trả lời câu hỏi sau một cách chính xác và chi tiết:

Câu hỏi: {message}

Trả lời bằng tiếng Việt."""
        else:
            prompt = f"""Không tìm thấy tài liệu liên quan trong hệ thống.

Hãy trả lời câu hỏi sau dựa trên kiến thức chung, và đề nghị người dùng upload tài liệu nếu cần thông tin cụ thể hơn:

Câu hỏi: {message}

Trả lời bằng tiếng Việt."""

        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            result = response
            
            if has_docs:
                doc_refs = ", ".join(
                    f"Đoạn {i}" for i in range(1, len(relevant_docs) + 1)
                )
                result += f"\n\n---\n📚 *Thông tin được trích dẫn từ tài liệu đã upload ({doc_refs})*"
            
            return result
        except Exception as e:
            logger.error(f"RAGAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"

class AcademicAgent:
    """
    Specialized agent for academic advising
    Uses ReAct pattern with tools for querying course data
    """
    
    def __init__(self):
        self.service = openrouter_service
        # Chỉ dùng tools trong allowlist — tránh các lecturer/cohort tools
        academic_tools = [
            tool for tool in tool_registry.list_all()
            if tool.name in _ACADEMIC_TOOL_NAMES
        ]
        self.planning_agent = PlanningAgent()  # NEW: For complex multi-step tasks
        self.react_agent = ReActAgent(tools=academic_tools)
        # Streaming queries that need step-by-step visualization should stay read-only.
        self.read_only_react_agent = ReActAgent(tools=self.planning_agent.read_only_tools)

    @staticmethod
    def _is_step_by_step_query(message: str) -> bool:
        msg = message.lower()
        return any(k in msg for k in ["lộ trình", "roadmap", "quy trình", "từng bước", "kế hoạch chi tiết"])

    def get_stream_react_agent(self, message: str) -> ReActAgent:
        """Select a safe streaming agent variant based on query intent."""
        if self._is_step_by_step_query(message):
            return self.read_only_react_agent
        return self.react_agent

    @staticmethod
    def _is_general_roadmap_query(message: str) -> bool:
        """Detect generic roadmap queries that should use quick single-call response."""
        msg = message.lower().strip()
        has_roadmap_intent = any(k in msg for k in ["lộ trình", "roadmap", "learning path"])
        if not has_roadmap_intent:
            return False

        # If user asks for action/execution, keep advanced flows.
        execution_markers = [
            "tạo task", "create task", "quản lý mục tiêu", "manage_goals", "manage_plans",
            "đăng ký môn", "execute_enrollment", "queue_action", "phê duyệt", "duyệt",
        ]
        if any(k in msg for k in execution_markers):
            return False

        # If user requests personalized plan based on private academic data, allow planning/tools.
        personalized_markers = [
            "gpa", "điểm", "tín chỉ", "của tôi", "theo hồ sơ", "theo điểm", "theo lịch",
            "môn còn thiếu", "học kỳ này", "kỳ này", "dựa trên dữ liệu của tôi",
        ]
        if any(k in msg for k in personalized_markers):
            return False

        return True
    
    def _needs_planning(self, message: str) -> bool:
        """Detect if query requires multi-step planning"""
        if self._is_general_roadmap_query(message):
            logger.info("Skipping planning for generic roadmap query to reduce latency")
            return False

        # Complex query patterns that benefit from planning
        planning_indicators = [
            # Multiple actions
            r'tạo.*và.*gửi',  # tạo ... và gửi
            r'lập.*và.*thực hiện',  # lập ... và thực hiện
            r'phân tích.*và.*đề xuất',  # phân tích ... và đề xuất
            r'so sánh.*và',  # so sánh ... và
            # Multi-step words
            r'kế hoạch.*chi tiết',
            r'quy trình',
            r'từng bước',
            r'lộ trình',
            r'roadmap',
            # Comprehensive analysis
            r'tổng hợp.*phân tích',
            r'đánh giá.*toàn diện',
            r'báo cáo.*đầy đủ',
        ]
        
        message_lower = message.lower()
        for pattern in planning_indicators:
            if re.search(pattern, message_lower):
                logger.info(f"Detected planning need: pattern '{pattern}'")
                return True
        
        # Also check for multiple conjunctions
        conjunction_count = sum(1 for word in ['và', 'rồi', 'sau đó', 'tiếp theo', 'cuối cùng'] 
                               if word in message_lower)
        if conjunction_count >= 2:
            logger.info(f"Detected planning need: {conjunction_count} conjunctions")
            return True
        
        return False

    @staticmethod
    def _is_direct_registration_task_request(message: str) -> bool:
        """Detect explicit request to create registration task for next term."""
        msg = message.lower()
        wants_task = any(k in msg for k in ["tạo task", "tao task", "tạo nhiệm vụ", "tao nhiem vu"])
        wants_registration = any(k in msg for k in ["đăng ký", "dang ky", "môn", "học phần"])
        wants_next_term = any(k in msg for k in ["kỳ sau", "kì sau", "kỳ tới", "kì tới", "học kỳ tới", "học kỳ sau"])
        return wants_task and wants_registration and wants_next_term

    async def _create_registration_task_direct(self, message: str, context: dict) -> tuple:
        """Direct deterministic flow for demo stability: generate options then create task."""
        created_task_ids = []
        student_info = context.get("student_info", {})
        student_id = student_info.get("student_id")
        db = tool_registry._db

        if not db or not student_id:
            return (
                "Mình chưa đủ dữ liệu phiên làm việc để tạo task tự động ngay lúc này. "
                "Bạn vui lòng thử lại trong vài giây nữa.",
                created_task_ids,
            )

        min_credits = 12
        max_credits = 22
        msg = message.lower()
        min_match = re.search(r"tối\s*thiểu\s*(\d{1,2})", msg)
        max_match = re.search(r"tối\s*đa\s*(\d{1,2})", msg)
        if min_match:
            min_credits = max(9, min(24, int(min_match.group(1))))
        if max_match:
            max_credits = max(9, min(30, int(max_match.group(1))))
        if max_credits < min_credits:
            max_credits = min_credits

        # Resolve next term if possible.
        next_term_id = None
        next_term_name = "kỳ tới"
        try:
            from app.models.academic import Term
            current_term = db.query(Term).filter(Term.is_current == True).first()
            if current_term:
                next_term = db.query(Term).filter(
                    Term.start_date.isnot(None),
                    Term.start_date > (current_term.start_date or datetime.min)
                ).order_by(Term.start_date.asc()).first()
                if not next_term:
                    next_term = db.query(Term).filter(Term.id > current_term.id).order_by(Term.id.asc()).first()
                if next_term:
                    next_term_id = next_term.id
                    next_term_name = next_term.name
        except Exception as term_err:
            logger.warning(f"Cannot resolve next term for direct task flow: {term_err}")

        options_result = await generate_registration_options(
            db=db,
            student_id=student_id,
            term_id=next_term_id,
            min_credits=min_credits,
            max_credits=max_credits,
        )

        options = options_result.get("options", []) if isinstance(options_result, dict) else []
        if not options:
            return (
                "Mình chưa tạo được phương án đăng ký môn phù hợp cho kỳ tới từ dữ liệu hiện tại. "
                "Bạn có thể thử lại sau hoặc yêu cầu mình tư vấn môn học trước rồi tạo task.",
                created_task_ids,
            )

        best_option = sorted(
            options,
            key=lambda o: (
                o.get("recommendation_score", 0),
                o.get("estimated_gpa", 0),
                o.get("total_credits", 0),
            ),
            reverse=True,
        )[0]

        option_name = best_option.get("option_name") or best_option.get("option_id") or "phương án tối ưu"
        selected_courses = best_option.get("courses", [])
        course_bullets = []
        for idx, c in enumerate(selected_courses[:8], 1):
            code = c.get("code") or c.get("course_code", "N/A")
            name = c.get("name") or c.get("course_name", "N/A")
            credits = c.get("credits", "?")
            course_bullets.append(f"{idx}. {code} - {name} ({credits} TC)")

        task_title = f"Đăng ký môn {next_term_name} theo {option_name}"
        task_description = (
            f"Tạo tự động từ AI Advisor cho {next_term_name}. "
            f"Giới hạn tín chỉ: {min_credits}-{max_credits}. "
            f"Mục tiêu ưu tiên phương án có điểm khuyến nghị cao nhất."
        )

        task_result = await create_task(
            db=db,
            task_type="tuvan_dangky",
            title=task_title,
            student_id=student_id,
            priority="high",
            description=task_description,
            plan_steps=best_option.get("plan_steps_template"),
        )

        task_id = task_result.get("task_id")
        if task_id:
            created_task_ids.append(task_id)

        response_lines = [
            f"Mình đã tạo task đăng ký môn học phù hợp cho {next_term_name}.",
            f"Phương án được chọn tự động: {option_name} ({best_option.get('total_credits', 0)} tín chỉ, GPA dự kiến {best_option.get('estimated_gpa', 0)}).",
            "",
            "Danh sách môn đề xuất:",
            *(course_bullets or ["- Chưa có danh sách môn chi tiết."]),
            "",
            task_result.get("message", "Task đã được tạo và đang chờ bạn duyệt."),
        ]

        return "\n".join(response_lines), created_task_ids
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> tuple:
        """
        Provide academic advising with ReAct pattern or Planning for complex queries
        Can query real course data, schedules, and documents
        
        Returns: (response_text, created_task_ids)
        """
        student_info = context.get('student_info', {})
        created_task_ids = []

        # Deterministic shortcut for demo: create registration task immediately.
        if self._is_direct_registration_task_request(message):
            return await self._create_registration_task_direct(message, context)

        # Fast path for generic roadmap questions: avoid multi-step planning + tool loops.
        if self._is_general_roadmap_query(message):
            logger.info(f"AcademicAgent using quick roadmap path for: {message[:50]}...")
            personalization = _build_personalization_context(context)
            personal_block = f"\n\n{personalization}" if personalization else ""
            prompt = f"""Bạn là cố vấn học tập của Trường Đại học Đại Nam (DNU).

{personal_block}

Câu hỏi: {message}

YÊU CẦU:
1. Trả lời nhanh, thực tiễn, không gọi công cụ và không tạo task.
2. Chia roadmap thành 4 giai đoạn rõ ràng (Nền tảng -> Cốt lõi ML -> Deep Learning -> Dự án/Portfolio).
3. Mỗi giai đoạn gồm: mục tiêu, kỹ năng/môn nên học, tài nguyên gợi ý, đầu ra kỳ vọng.
4. Kết thúc bằng checklist 30 ngày đầu để người học bắt đầu ngay.

Trả lời bằng tiếng Việt, ngắn gọn nhưng đủ hành động."""
            try:
                response = await self.service.generate_content(prompt, model_preference=model_preference)
                return response + "\n\n⚡ *Tư vấn nhanh*", created_task_ids
            except Exception as e:
                logger.error(f"Quick roadmap path failed: {e}")
        
        # NEW: Check if needs planning (complex multi-step query)
        if self._needs_planning(message):
            logger.info(f"AcademicAgent using PlanningAgent for complex query: {message[:50]}...")
            try:
                plan = await self.planning_agent.decompose_task(message, context)
                result_plan = await self.planning_agent.execute_plan(plan, context)
                
                if result_plan:
                    response = await self.planning_agent.synthesize_results(result_plan, context)
                    response += "\n\n🎯 *Kế hoạch đa bước (Planning Agent)*"
                    
                    # Extract any created tasks from the agent traces
                    for step in result_plan.steps:
                        if step.agent_trace and step.agent_trace.created_tasks:
                            created_task_ids.extend(step.agent_trace.created_tasks)
                            
                    return response, created_task_ids
            except Exception as e:
                logger.error(f"PlanningAgent error: {e}, falling back to ReAct")
        
        # Check if question requires data lookup - MORE KEYWORDS
        needs_tools = any(keyword in message.lower() for keyword in [
            'đăng ký', 'môn học', 'lịch học', 'tkb', 'thời khóa biểu',
            'tín chỉ', 'còn lại', 'tốt nghiệp', 'học phần', 'khóa học',
            'course', 'schedule', 'register', 'enroll', 'available',
            'xem', 'lịch', 'kỳ này', 'semester', 'credit'
        ])
        
        if needs_tools:
            logger.info(f"AcademicAgent using ReAct pattern for: {message[:50]}...")
            try:
                trace = await self.react_agent.run(message, context, model_preference=model_preference)
                
                if trace.success and trace.final_answer:
                    response = trace.final_answer
                    response += "\n\n🎓 *Tư vấn học vụ dựa trên dữ liệu thực từ database*"
                    created_task_ids = trace.created_tasks
                    return response, created_task_ids
                else:
                    logger.warning(f"ReAct agent failed: {trace.error}")
            except Exception as e:
                logger.error(f"ReAct agent error in AcademicAgent: {e}")
        
        # Fallback: Use RAG for document-based questions
        relevant_docs = rag_service.search_similar(message, top_k=3, min_similarity=0.35)
        doc_context = ""
        if relevant_docs:
            doc_context = "\n\nThông tin tham khảo từ tài liệu:\n"
            for i, doc in enumerate(relevant_docs, 1):
                doc_context += f"[Đoạn {i}]: {doc['text'][:500]}\n"
        
        personalization = _build_personalization_context(context)
        personal_block = f"\n\n{personalization}" if personalization else ""
        
        prompt = f"""Bạn là cố vấn học vụ AI của Trường Đại học Đại Nam (DNU).

Thông tin sinh viên:
- Mã SV: {student_info.get('student_code', 'N/A')}
- Khóa: {student_info.get('cohort', 'N/A')}
- Ngành: {student_info.get('major', 'N/A')}
- Kỳ hiện tại: {student_info.get('current_semester', 'N/A')}
- Tín chỉ: {student_info.get('credits_earned', 0)}/{student_info.get('credits_required', 0)}
- GPA: {student_info.get('gpa_4', 0)}/4.0
{doc_context}{personal_block}

Câu hỏi: {message}

Hãy tư vấn về:
- Đăng ký môn học phù hợp
- Chương trình đào tạo
- Quy chế, quy định học vụ
- Kế hoạch học tập
- Nếu sinh viên có mục tiêu, hãy liên hệ câu trả lời với mục tiêu đó

Trả lời bằng tiếng Việt, cụ thể và hữu ích."""

        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            result = response + "\n\n🎓 *Tư vấn học vụ*"
            if relevant_docs:
                result += " (có tham khảo tài liệu)"
            return result, created_task_ids
        except Exception as e:
            logger.error(f"AcademicAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}", created_task_ids

class AnalyticsAgent:
    """
    Specialized agent for academic analytics
    Uses ReAct pattern with tools for data-driven analysis
    """
    
    def __init__(self):
        self.service = openrouter_service
        # Chỉ dùng read-only + calculation tools — không có execute_enrollment
        analytics_tools = [
            tool for tool in tool_registry.list_all()
            if tool.name in _ANALYTICS_TOOL_NAMES
        ]
        self.react_agent = ReActAgent(tools=analytics_tools)
        self.planning_agent = PlanningAgent()  # NEW: For complex analysis
    
    def _needs_planning(self, message: str) -> bool:
        """Detect if analytics query requires multi-step planning"""
        planning_indicators = [
            r'so sánh.*và',
            r'phân tích.*xu hướng.*và',
            r'dự đoán.*và',
            r'tính.*đề xuất',
            r'đánh giá.*cải thiện',
            r'báo cáo.*chi tiết',
        ]
        
        message_lower = message.lower()
        for pattern in planning_indicators:
            if re.search(pattern, message_lower):
                logger.info(f"AnalyticsAgent detected planning need: pattern '{pattern}'")
                return True
        return False
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> str:
        """
        Analyze academic performance using Planning or ReAct pattern with tools
        Agent can query grades, calculate trends, predict GPA, etc.
        TRUE AGENT: Always uses tools when data is needed
        """
        student_info = context.get('student_info', {})
        
        # NEW: Check if needs planning (complex analysis)
        if self._needs_planning(message):
            logger.info(f"AnalyticsAgent using PlanningAgent for complex query: {message[:50]}...")
            try:
                plan = await self.planning_agent.decompose_task(message, context)
                result_plan = await self.planning_agent.execute_plan(plan, context)
                
                if result_plan:
                    response = await self.planning_agent.synthesize_results(result_plan, context)
                    response += "\n\n📊 *Phân tích đa chiều (Planning Agent)*"
                    return response
            except Exception as e:
                logger.error(f"PlanningAgent error: {e}, falling back to ReAct")
        
        # Check if question requires data analysis - MORE AGGRESSIVE
        needs_tools = any(keyword in message.lower() for keyword in [
            'điểm', 'gpa', 'xu hướng', 'phân tích', 'dự đoán', 'predict',
            'tín chỉ', 'kết quả', 'tiến bộ', 'tốt nghiệp', 'credit',
            'xem', 'cho', 'biết', 'thế nào', 'bao nhiêu', 'kỳ', 'học kỳ',
            'môn', 'course', 'grade', 'semester'
        ])
        
        if needs_tools:
            # Use ReAct agent to handle complex reasoning with tools
            logger.info(f"AnalyticsAgent using ReAct pattern for: {message[:50]}...")
            try:
                trace = await self.react_agent.run(message, context, model_preference=model_preference)
                
                logger.info(f"ReAct trace - Success: {trace.success}, Has answer: {trace.final_answer is not None}, Steps: {trace.total_steps}")
                
                if trace.success and trace.final_answer:
                    response = trace.final_answer
                    logger.info(f"Using ReAct response (length: {len(response)} chars)")
                    
                    # Smart enhancement: If answer is too short but we have observation data, append it
                    # Lower threshold to catch more cases
                    if len(response) < 100 and trace.steps:
                        logger.info(f"Response too short ({len(response)} chars), checking for observation data")
                        # Look for the TOOL QUERY step (not Final Answer step which has no observation)
                        query_step = None
                        for step in trace.steps:
                            if step.observation_full and not step.observation.startswith("ERROR:"):
                                query_step = step
                                break
                        
                        if query_step and query_step.observation_full:
                            logger.info(f"Found query observation_full (length: {len(query_step.observation_full)})")
                            try:
                                logger.info("Enhancing response with observation data")
                                # Parse observation as JSON to extract key data
                                import json
                                obs_data = json.loads(query_step.observation_full)
                                
                                # Format based on data type
                                if "grades" in obs_data:
                                    grades_list = obs_data["grades"]  # Show all courses
                                    response += "\n\n📚 **Chi tiết điểm số:**\n"
                                    for i, grade in enumerate(grades_list, 1):
                                        course = grade.get("course_name", "N/A")
                                        score = grade.get("total_10") or grade.get("letter_grade", "N/A")
                                        credits = grade.get("credits", "")
                                        response += f"{i}. {course} ({credits}TC): {score}\n"
                                    logger.info(f"Added {len(grades_list)} grades to response")
                                elif "schedule" in obs_data:
                                    schedule_list = obs_data["schedule"][:8]
                                    response += "\n\n📅 **Lịch học:**\n"
                                    for i, item in enumerate(schedule_list, 1):
                                        course = item.get("course_name", "N/A")
                                        time = item.get("schedule", "N/A")
                                        response += f"{i}. {course} - {time}\n"
                                    logger.info(f"Added {len(schedule_list)} schedule items to response")
                            except Exception as e:
                                logger.error(f"Failed to parse observation: {e}")
                                # If can't parse, just mention we have data
                                response += "\n\n*(Dữ liệu chi tiết đã được truy vấn thành công)*"
                    
                    # Add analytical perspective with tool usage indicator
                    response += "\n\n📊 *Phân tích dựa trên dữ liệu thực từ database*"
                    return response
                else:
                    logger.warning(f"ReAct agent returned empty or failed: {trace.error}")
                    logger.warning(f"Final answer present: {trace.final_answer is not None}, Success: {trace.success}")
                    # Continue to fallback
            except Exception as e:
                logger.error(f"ReAct agent error: {e}")
                import traceback
                logger.error(traceback.format_exc())
                # Continue to fallback
        
        # Fallback: Simple analytical response without tools
        gpa = student_info.get('gpa_4', 0)
        status = student_info.get('academic_status', 'N/A')
        risk_level = "thấp"
        if gpa < 2.0 or status in ['warning', 'probation']:
            risk_level = "CAO"
        elif gpa < 2.5:
            risk_level = "trung bình"
        
        personalization = _build_personalization_context(context)
        personal_block = f"\n\n{personalization}" if personalization else ""
        
        prompt = f"""Bạn là chuyên gia phân tích học tập của Trường Đại học Đại Nam (DNU).

Dữ liệu sinh viên:
- GPA: {gpa}/4.0 ({student_info.get('gpa_10', 0)}/10)
- Tín chỉ: {student_info.get('credits_earned', 0)}/{student_info.get('credits_required', 0)}
- Tình trạng: {status}
- Mức độ rủi ro: {risk_level}
{personal_block}

Câu hỏi: {message}

Hãy phân tích và đưa ra:
- Đánh giá hiện trạng học tập cụ thể
- Dự đoán rủi ro (nếu có)
- Đề xuất cải thiện thực tế dựa trên mục tiêu cá nhân (nếu có)
- So sánh với mức trung bình (GPA 2.5-3.0)

Trả lời bằng tiếng Việt, dựa trên dữ liệu."""

        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            return response + "\n\n📊 *Phân tích học tập*"
        except Exception as e:
            logger.error(f"AnalyticsAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"

class ScheduleAgent:
    """
    Specialized agent for schedule optimization
    Uses ReAct pattern with tools for schedule analysis
    """
    
    def __init__(self):
        self.service = openrouter_service
        # Tool set chính xác cho việc tư vấn lịch học
        schedule_tools = [
            tool for tool in tool_registry.list_all()
            if tool.name in _SCHEDULE_TOOL_NAMES
        ]
        self.react_agent = ReActAgent(tools=schedule_tools)
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> str:
        """
        Help with timetable and schedule using ReAct pattern
        Can query actual schedule data
        """
        needs_tools = any(keyword in message.lower() for keyword in [
            'lịch', 'tkb', 'thời khóa biểu', 'schedule', 'môn học',
            'timetable', 'class', 'xem lịch', 'học hôm nay', 'ngày',
            'tuần này', 'kỳ này', 'học gì', 'available course'
        ])
        
        if needs_tools:
            logger.info(f"ScheduleAgent using ReAct pattern for: {message[:50]}...")
            try:
                trace = await self.react_agent.run(message, context, model_preference=model_preference)
                
                if trace.success and trace.final_answer:
                    response = trace.final_answer
                    response += "\n\n📅 *Tư vấn lịch học dựa trên dữ liệu thực từ database*"
                    return response
                else:
                    logger.warning(f"ReAct agent failed: {trace.error}")
            except Exception as e:
                logger.error(f"ReAct agent error in ScheduleAgent: {e}")
        
        # Fallback to general advice
        personalization = _build_personalization_context(context)
        personal_block = f"\n\n{personalization}" if personalization else ""
        
        prompt = f"""Bạn là chuyên gia tư vấn thời khóa biểu của Trường Đại học Đại Nam (DNU).
{personal_block}

Câu hỏi: {message}

Hãy tư vấn về:
- Sắp xếp lịch học hợp lý (không quá nặng 1 ngày)
- Tránh xung đột thời gian
- Cân bằng khối lượng học tập trong tuần
- Tối ưu hóa thời gian di chuyển và nghỉ ngơi

Trả lời bằng tiếng Việt, thực tế và hữu ích."""

        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            return response + "\n\n📅 *Tư vấn lịch học*"
        except Exception as e:
            logger.error(f"ScheduleAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"

class GeneralAgent:
    """General conversation agent with web search capabilities"""
    
    def __init__(self):
        self.service = openrouter_service
        general_tools = [
            tool for tool in tool_registry.list_all()
            if tool.name in _GENERAL_TOOL_NAMES
        ]
        self.react_agent = ReActAgent(tools=general_tools)
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> str:
        """Handle general conversation and web search"""
        
        # Check if query needs web search or documents
        needs_tools = any(keyword in message.lower() for keyword in [
            'tìm kiếm', 'tìm trên mạng', 'tra cứu', 'thời tiết', 'hôm nay', 'tin tức',
            'thế nào', 'là gì', 'ở đâu', 'khi nào', 'cập nhật', 'kẹt xe', 'trên mạng',
            'máy tính', 'vấn đề', 'search', 'hiện tại', 'tình hình', 'mới nhất',
            'huggingface', 'model ai', 'mô hình ai', 'download', 'mới ra',
            'tạo mục tiêu', 'thêm mục tiêu', 'mục tiêu', 'kế hoạch', 'plan', 'tạo đi', 'làm đi'
        ])
        
        if needs_tools:
            logger.info(f"GeneralAgent using ReAct pattern for: {message[:50]}...")
            try:
                trace = await self.react_agent.run(message, context, model_preference=model_preference)
                if trace.success and trace.final_answer:
                    return trace.final_answer + "\n\n🌐 *Tra cứu bởi FIT-EduChat (DNU-NeuroCore)*"
                else:
                    logger.warning(f"ReAct agent failed in GeneralAgent: {trace.error}")
            except Exception as e:
                logger.error(f"ReAct agent error in GeneralAgent: {e}")
        
        # Fallback to normal response
        relevant_docs = rag_service.search_similar(message, top_k=3, min_similarity=0.4)
        doc_context = ""
        if relevant_docs:
            doc_context = "\n\nThông tin tham khảo:\n"
            for i, doc in enumerate(relevant_docs, 1):
                doc_context += f"[Đoạn {i}]: {doc['text'][:400]}\n"
        
        personalization = _build_personalization_context(context)
        personal_block = f"\n\n{personalization}" if personalization else ""
        
        prompt = f"""Bạn là trợ lý AI thông minh của Trường Đại học Đại Nam (DNU).
{doc_context}{personal_block}

Câu hỏi: {message}

Hãy trả lời một cách thân thiện, hữu ích bằng tiếng Việt.
Bạn có thể trả lời các kiến thức chung ngoài học vụ, nhưng hãy giữ thái độ chuyên nghiệp, lịch sự.
Nếu có thông tin từ tài liệu tham khảo hoặc kết quả tìm kiếm web, hãy tổng hợp và trả lời.
💡 MẸO TÌM KIẾM WEB DÀNH CHO BẠN: Nếu người dùng hỏi các chủ đề Công nghệ, AI toàn cầu (ví dụ: "model AI mới", "công nghệ mới"), bạn HÃY TỰ ĐỘNG DỊCH từ khoá sang Tiếng Anh (ví dụ: "latest AI models release 2026") trước khi đưa vào công cụ tìm kiếm để có kết quả chính xác nhất trên DuckDuckGo."""

        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            return response
        except Exception as e:
            logger.error(f"GeneralAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"

class ContentAgent:
    """Agent helping lecturers design lesson content and manage Zalo groups"""
    
    def __init__(self):
        self.service = openrouter_service
        # Add Zalo tools for lecturers
        content_tools = [
            tool for tool in tool_registry.list_all()
            if tool.name in _CONTENT_TOOL_NAMES
        ]
        self.react_agent = ReActAgent(tools=content_tools)
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> str:
        lecturer_info = context.get("lecturer_info", {})
        
        # Check if needs tools (Zalo, document search, etc.)
        needs_tools = any(keyword in message.lower() for keyword in [
            'zalo', 'nhóm', 'group', 'gửi tin', 'thông báo', 'nhắc nhở',
            'tài liệu', 'document', 'slide', 'quiz', 'đề thi',
            'danh sách', 'list', 'xem', 'cho tôi'
        ])
        
        if needs_tools:
            logger.info(f"ContentAgent using ReAct pattern for: {message[:50]}...")
            try:
                trace = await self.react_agent.run(message, context, model_preference=model_preference)
                
                if trace.success and trace.final_answer:
                    response = trace.final_answer
                    response += "\n\n🧩 *Trợ lý giảng viên (có sử dụng công cụ)*"
                    return response
                else:
                    logger.warning(f"ReAct agent failed: {trace.error}")
            except Exception as e:
                logger.error(f"ReAct agent error in ContentAgent: {e}")
        
        # Fallback: Use RAG for document-based questions
        relevant_docs = rag_service.search_similar(message, top_k=3, min_similarity=0.35)
        doc_context = ""
        if relevant_docs:
            doc_context = "\n\nTài liệu tham khảo:\n"
            for i, doc in enumerate(relevant_docs, 1):
                doc_context += f"[Đoạn {i}]: {doc['text'][:500]}\n"
        
        prompt = f"""Bạn là chuyên gia thiết kế học liệu của Trường Đại học Đại Nam (DNU), hỗ trợ giảng viên.

Thông tin giảng viên:
- Họ tên: {lecturer_info.get('full_name', 'N/A')}
- Khoa/Bộ môn: {lecturer_info.get('department', 'N/A')}
- Học vị: {lecturer_info.get('title', 'N/A')}
{doc_context}

Câu hỏi: {message}

Hãy hỗ trợ:
- Xây dựng outline bài giảng, slide hoặc hoạt động lớp học
- Gợi ý phương pháp truyền đạt sinh động
- Tích hợp dự án nhỏ hoặc bài thực hành
- Quản lý nhóm Zalo và gửi thông báo

Trả lời bằng tiếng Việt, cấu trúc rõ ràng và có thể hành động."""
        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            result = response + "\n\n🧩 *Thiết kế bài giảng*"
            if relevant_docs:
                result += " (có tham khảo tài liệu)"
            return result
        except Exception as e:
            logger.error(f"ContentAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"


class AssessmentAgent:
    """Agent for building assessments"""
    
    def __init__(self):
        self.service = openrouter_service
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> str:
        lecturer_info = context.get("lecturer_info", {})
        
        # Search for relevant assessment materials
        relevant_docs = rag_service.search_similar(message, top_k=3, min_similarity=0.35)
        doc_context = ""
        if relevant_docs:
            doc_context = "\n\nTài liệu tham khảo:\n"
            for i, doc in enumerate(relevant_docs, 1):
                doc_context += f"[Đoạn {i}]: {doc['text'][:500]}\n"
        
        prompt = f"""Bạn là chuyên gia thiết kế đánh giá của Trường Đại học Đại Nam (DNU), hỗ trợ giảng viên.

Thông tin giảng viên:
- Họ tên: {lecturer_info.get('full_name', 'N/A')}
- Khoa/Bộ môn: {lecturer_info.get('department', 'N/A')}
{doc_context}

Câu hỏi: {message}

Hãy hỗ trợ:
- Tạo câu hỏi trắc nghiệm/tự luận với đáp án
- Đề xuất rubric, thang điểm rõ ràng
- Gợi ý cách phân loại độ khó và đánh giá năng lực

Trả lời bằng tiếng Việt, liệt kê cụ thể."""
        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            result = response + "\n\n📝 *Thiết kế đánh giá*"
            if relevant_docs:
                result += " (có tham khảo tài liệu)"
            return result
        except Exception as e:
            logger.error(f"AssessmentAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"


class ClassInsightsAgent:
    """Agent for classroom insights"""
    
    def __init__(self):
        self.service = openrouter_service
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast") -> str:
        lecturer_info = context.get("lecturer_info", {})
        prompt = f"""Bạn là chuyên gia phân tích lớp học của Trường Đại học Đại Nam (DNU), hỗ trợ giảng viên.

Thông tin giảng viên:
- Họ tên: {lecturer_info.get('full_name', 'N/A')}
- Khoa/Bộ môn: {lecturer_info.get('department', 'N/A')}

Câu hỏi: {message}

Hãy cung cấp:
- Phân tích hiệu quả lớp học và mức độ tham gia
- Nhận diện nhóm sinh viên có nguy cơ hoặc nổi bật
- Gợi ý hành động cá nhân hóa và thông điệp nên gửi

Trả lời bằng tiếng Việt, ưu tiên insight thực hành."""
        try:
            response = await self.service.generate_content(prompt, model_preference=model_preference)
            return response + "\n\n📈 *Phân tích lớp học*"
        except Exception as e:
            logger.error(f"ClassInsightsAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"


class ZaloAgent:
    """Agent for managing Zalo groups via chat commands"""
    
    def __init__(self):
        from app.services.zalo_agent_executor import zalo_agent_executor
        self.executor = zalo_agent_executor
        self.service = openrouter_service
    
    async def answer(self, message: str, context: dict, model_preference: str = "fast", db=None) -> str:
        """
        Handle Zalo group management commands
        Uses intent parser and executor to process commands
        """
        if not db:
            from app.database import SessionLocal
            db = SessionLocal()
            should_close = True
        else:
            should_close = False
        
        try:
            # Get lecturer info from context
            user_info = context.get("user_info", {})
            lecturer_id = user_info.get("lecturer_id")
            
            if not lecturer_id:
                # Try to get from database
                from app.models.lecturer import Lecturer
                from app.models.user import User
                user_id = user_info.get("user_id") or context.get("user_id")
                if user_id:
                    lecturer = db.query(Lecturer).filter(Lecturer.user_id == user_id).first()
                    if lecturer:
                        lecturer_id = lecturer.id
            
            if not lecturer_id:
                return (
                    "👋 Tính năng **quản lý nhóm Zalo** (tạo nhóm, gửi tin nhắn, nhắc lịch tự động) "
                    "hiện chỉ dành cho **giảng viên và cố vấn học tập**.\n\n"
                    "Nếu bạn là sinh viên và muốn được thêm vào nhóm Zalo lớp, "
                    "bạn có thể:\n"
                    "- Liên hệ trực tiếp cố vấn học tập (CVHT) của lớp\n"
                    "- Nhờ lớp trưởng hoặc ban cán sự lớp hỗ trợ\n\n"
                    "Tôi có thể hỗ trợ bạn về **học vụ, điểm số, lịch học, đăng ký môn** — "
                    "bạn cần tư vấn gì không? 😊"
                )
            
            # Execute the command
            result = await self.executor.execute(
                db=db,
                lecturer_id=lecturer_id,
                message=message,
                session_data={}
            )
            
            # Format response with details
            response = result.get("message", "Đã xử lý yêu cầu.")
            
            # Add detailed information if available
            if result.get("success") and result.get("data"):
                data = result["data"]
                logger.info(f"ZaloAgent data keys: {data.keys()}")
                logger.info(f"Has students: {'students' in data}")
                if "students" in data:
                    logger.info(f"Student count in data: {len(data['students'])}")
                
                if "group_name" in data:
                    response += f"\n\n📋 **Chi tiết nhóm:**"
                    response += f"\n• Tên nhóm: {data['group_name']}"
                    response += f"\n• Số thành viên: {data['member_count']}"
                    response += f"\n• ID nhóm: {data['group_id']}"
                    
                    # Show student list with phone numbers
                    if "students" in data and data["students"]:
                        students = data["students"]
                        response += f"\n\n👥 **Danh sách sinh viên có số Zalo ({len(students)} người):**"
                        
                        # Show all students with real phone numbers
                        for i, student in enumerate(students, 1):
                            name = student.get("full_name", "N/A")
                            code = student.get("student_code", "N/A")
                            phone = student.get("zalo_phone")
                            response += f"\n{i}. {name} ({code}) - {phone}"
                        
                        # Show warning if many students don't have phone
                        students_without_phone = data.get("students_without_phone", 0)
                        if students_without_phone > 0:
                            response += f"\n\n⚠️ **Lưu ý:** {students_without_phone} sinh viên chưa cập nhật số điện thoại Zalo."
                    else:
                        # No students with real phone numbers
                        response += f"\n\n⚠️ **Chưa có sinh viên nào cập nhật số điện thoại Zalo.**"
                        response += f"\n\nSinh viên cần cập nhật số điện thoại trong hồ sơ để được thêm vào nhóm."
                    
                    # Add note based on whether real Zalo group was created
                    group_id_str = str(data.get('group_id', ''))
                    zalo_group_id = data.get('zalo_group_id', group_id_str)
                    
                    # Check if it's a placeholder ID (starts with 'zalo_group_') or a real one (numeric)
                    is_real_zalo_group = zalo_group_id and not str(zalo_group_id).startswith('zalo_group_')
                    
                    if is_real_zalo_group:
                        response += f"\n\n✅ **Nhóm Zalo đã được tạo thành công** trên ứng dụng Zalo thật."
                        response += f"\n📝 Nhóm đã được lưu vào hệ thống để theo dõi và quản lý."
                    else:
                        response += f"\n\n💡 **Hướng dẫn tạo nhóm Zalo thật:**"
                        response += f"\n1. Mở ứng dụng Zalo trên điện thoại"
                        response += f"\n2. Tạo nhóm mới với tên: {data['group_name']}"
                        response += f"\n3. Thêm thành viên bằng số điện thoại từ danh sách trên"
                        response += f"\n4. Zalo cho phép thêm nhiều người cùng lúc bằng cách nhập số điện thoại"
                        response += f"\n\n📝 Nhóm đã được lưu vào hệ thống để theo dõi và quản lý."
            
            logger.info(f"ZaloAgent final response length: {len(response)} chars")
            return response
            
        except Exception as e:
            logger.error(f"ZaloAgent error: {e}")
            return f"Xin lỗi, có lỗi khi xử lý: {str(e)[:100]}"
        finally:
            if should_close:
                db.close()


class MultiAgentOrchestrator:
    """
    Main orchestrator that routes queries to appropriate agents
    Enhanced with database session passing for tool usage
    """
    
    def __init__(self, available_agents: Optional[List[AgentType]] = None):
        self.agent_instances = {
            AgentType.RAG: RAGAgent(),
            AgentType.ACADEMIC: AcademicAgent(),
            AgentType.ANALYTICS: AnalyticsAgent(),
            AgentType.SCHEDULE: ScheduleAgent(),
            AgentType.GENERAL: GeneralAgent(),
            AgentType.CONTENT: ContentAgent(),
            AgentType.ASSESSMENT: AssessmentAgent(),
            AgentType.CLASS_INSIGHTS: ClassInsightsAgent(),
            AgentType.ZALO_AGENT: ZaloAgent(),
        }
        self.available_agents = available_agents or list(self.agent_instances.keys())
        self.router = RouterAgent(self.available_agents)
        self._db = None
    
    def set_db(self, db):
        """Set database session for tools to use"""
        self._db = db
        tool_registry.set_db(db)
    
    def _resolve_agent(self, preferred_agent: Optional[str]) -> Optional[AgentType]:
        if not preferred_agent:
            return None
        preferred_agent = preferred_agent.lower()
        for agent_type in AgentType:
            if agent_type.value == preferred_agent:
                return agent_type if agent_type in self.available_agents else None
        return None
    
    async def process(
        self,
        message: str,
        context: dict,
        preferred_agent: Optional[str] = None,
        model_preference: str = "fast",
        db = None
    ) -> Dict[str, str]:
        """
        Process user message through multi-agent system
        
        Args:
            message: User's question/request
            context: Context including student_info, conversation_history, etc.
            preferred_agent: Optional agent type to force
            model_preference: "fast" (Gemini) or "deep" (DeepSeek R1)
            db: Database session for tools
        
        Returns:
            Dict with response, agent_used, agent_profile, etc.
        """
        
        # Set database for tools if provided
        if db:
            self.set_db(db)
        
        locked_agent = self._resolve_agent(preferred_agent)
        routing_mode = "locked" if locked_agent else "auto"
        
        # Step 1: Determine agent
        agent_type = locked_agent or await self.router.classify_intent(message, context)
        
        # Log agent selection
        logger.info(f"Selected agent: {agent_type.value} for query: {message[:60]}...")
        
        # Step 2: Route to appropriate agent with model preference
        agent = self.agent_instances[agent_type]
        result = await agent.answer(message, context, model_preference=model_preference)
        
        # Handle tuple return (response, created_tasks) or single string return
        if isinstance(result, tuple):
            response, created_task_ids = result
        else:
            response = result
            created_task_ids = []
        
        profile = AGENT_PROFILES.get(agent_type, {"type": agent_type.value})
        
        # Add metadata about agent capabilities
        used_react = "dựa trên dữ liệu thực" in response.lower() or "database" in response.lower()
        
        return {
            "response": response,
            "agent_used": agent_type.value,
            "agent_profile": profile,
            "system_profile": SYSTEM_PROFILE,
            "routing_mode": routing_mode,
            "message": message,
            "created_tasks": created_task_ids,  # Add created task IDs
            "used_react_tools": used_react
        }
    
    async def process_stream(
        self,
        message: str,
        context: dict,
        preferred_agent: Optional[str] = None,
        model_preference: str = "fast",
        db = None
    ):
        """
        Stream ReAct process events for real-time UI updates
        Yields events for routing, thinking, actions, and final answer
        """
        # Set database for tools if provided
        if db:
            self.set_db(db)
        
        locked_agent = self._resolve_agent(preferred_agent)
        routing_mode = "locked" if locked_agent else "auto"
        
        # Step 1: Determine agent
        agent_type = locked_agent or await self.router.classify_intent(message, context)
        
        # Emit routing event
        yield {
            "type": "routing",
            "agent": agent_type.value,
            "mode": routing_mode,
            "profile": AGENT_PROFILES.get(agent_type, {"type": agent_type.value})
        }
        
        logger.info(f"Selected agent: {agent_type.value} for query: {message[:60]}...")
        
        # Step 2: Check if agent supports ReAct streaming
        agent = self.agent_instances[agent_type]
        
        # For analytics/academic/schedule agents with ReAct
        if hasattr(agent, 'react_agent') and hasattr(agent.react_agent, 'run_stream'):
            # Dùng ReAct chỉ khi query có khả năng cần tool (data lookup)
            # Câu hỏi hội thoại đơn giản → gọi agent.answer() trực tiếp (1 LLM call thay vì 2+)
            _DATA_KEYWORDS = {
                'điểm', 'gpa', 'lịch', 'tkb', 'thời khóa biểu', 'đăng ký',
                'tín chỉ', 'môn học', 'học phần', 'bảng điểm', 'kết quả',
                'tốt nghiệp', 'ctđt', 'chương trình', 'lịch thi', 'thông tin',
                'lịch học', 'phòng học', 'buổi học', 'hôm nay', 'ngày mai',
                'học kỳ', 'semester', 'nợ môn', 'thiếu môn', 'còn thiếu',
                # Step-by-step advisory keywords
                'lộ trình', 'roadmap', 'quy trình', 'từng bước',
                # Follow-up action keywords — user picks/confirms a plan
                'phương án', 'chọn phương án', 'lựa chọn', 'chọn a', 'chọn b',
                'đồng ý', 'xác nhận', 'tiến hành', 'thực hiện', 'đăng ký ngay',
                # Zalo keywords for lecturers
                'zalo', 'nhóm', 'group', 'gửi tin', 'thông báo', 'nhắc nhở',
                'danh sách', 'list', 'xem', 'cho tôi', 'sinh viên',
            }
            msg_lower = message.lower()
            needs_tool = any(kw in msg_lower for kw in _DATA_KEYWORDS)
            if (
                agent_type == AgentType.ACADEMIC
                and hasattr(agent, '_is_step_by_step_query')
                and agent._is_step_by_step_query(message)
            ):
                needs_tool = True
                logger.info("Force streaming tool mode for step-by-step academic query")
            if agent_type == AgentType.ACADEMIC and hasattr(agent, '_is_direct_registration_task_request'):
                try:
                    if agent._is_direct_registration_task_request(message):
                        logger.info("Direct registration-task flow in streaming mode")
                        result = await agent.answer(message, context, model_preference=model_preference)
                        if isinstance(result, tuple):
                            response = result[0]
                            created_tasks = result[1]
                        else:
                            response = result
                            created_tasks = []
                        yield {
                            "type": "answer",
                            "content": response,
                            "agent": agent_type.value,
                            "created_tasks": created_tasks
                        }
                        return
                except Exception as direct_err:
                    logger.warning(f"Direct registration-task flow failed, fallback to ReAct stream: {direct_err}")

            if needs_tool:  # noqa: E111
                # Stream ReAct events with enhancement
                stream_react_agent = agent.react_agent
                if agent_type == AgentType.ACADEMIC and hasattr(agent, 'get_stream_react_agent'):
                    try:
                        stream_react_agent = agent.get_stream_react_agent(message)
                    except Exception as select_err:
                        logger.warning(f"Failed selecting stream react agent variant: {select_err}")

                all_events = []
                has_observation_data = False
                async for event in stream_react_agent.run_stream(message, context, model_preference):
                    all_events.append(event)
                    
                    if event.get('type') == 'observation' and not event.get('is_error'):
                        has_observation_data = True
                    
                    # Check if final answer and enhance if needed
                    if event.get('type') == 'answer':
                        answer_content = event.get('content', '')
                        
                        # Smart enhancement: If answer is short/generic, enrich with observation data
                        if len(answer_content) < 200:
                            # Collect all observation data
                            for evt in all_events:
                                if evt.get('type') == 'observation' and evt.get('content_full'):
                                    try:
                                        obs_data = json.loads(evt['content_full'])
                                        
                                        if "grades" in obs_data:
                                            grades_list = obs_data["grades"]
                                            answer_content += "\n\n📚 **Chi tiết điểm số:**\n"
                                            for i, grade in enumerate(grades_list, 1):
                                                course = grade.get("course_name", "N/A")
                                                score = grade.get("total_10") or grade.get("letter_grade", "N/A")
                                                credits = grade.get("credits", "")
                                                letter = grade.get("letter_grade", "")
                                                line = f"{i}. **{course}**"
                                                if credits:
                                                    line += f" ({credits}TC)"
                                                line += f": {score}"
                                                if letter:
                                                    line += f" ({letter})"
                                                answer_content += line + "\n"
                                            if obs_data.get("gpa_10") or obs_data.get("gpa_4"):
                                                answer_content += f"\n🎯 **GPA**: {obs_data.get('gpa_10', 'N/A')}/10 ({obs_data.get('gpa_4', 'N/A')}/4.0)\n"
                                            logger.info(f"Enhanced streaming answer with {len(grades_list)} grades")
                                            
                                        elif "schedule" in obs_data or "timetable" in obs_data:
                                            schedule_list = (obs_data.get("schedule") or obs_data.get("timetable", []))[:10]
                                            answer_content += "\n\n📅 **Lịch học:**\n"
                                            for i, item in enumerate(schedule_list, 1):
                                                course = item.get("course_name", "N/A")
                                                time_str = item.get("schedule") or item.get("time", "N/A")
                                                room = item.get("room", "")
                                                line = f"{i}. **{course}** - {time_str}"
                                                if room:
                                                    line += f" (phòng {room})"
                                                answer_content += line + "\n"
                                            logger.info(f"Enhanced streaming answer with schedule")
                                            
                                        elif "courses" in obs_data:
                                            courses_list = obs_data["courses"][:10]
                                            answer_content += "\n\n📖 **Danh sách môn học:**\n"
                                            for i, course in enumerate(courses_list, 1):
                                                name = course.get("name") or course.get("course_name", "N/A")
                                                code = course.get("code") or course.get("course_code", "")
                                                credits = course.get("credits", "")
                                                line = f"{i}. **{name}**"
                                                if code:
                                                    line += f" ({code})"
                                                if credits:
                                                    line += f" - {credits}TC"
                                                answer_content += line + "\n"
                                            logger.info(f"Enhanced streaming answer with {len(courses_list)} courses")
                                        
                                        else:
                                            # Generic data: include as formatted text
                                            obs_text = evt.get('content', '')
                                            if obs_text and not obs_text.startswith("ERROR") and len(obs_text) > 20:
                                                answer_content += f"\n\n📋 **Dữ liệu chi tiết:**\n{obs_text[:1500]}\n"
                                                logger.info(f"Enhanced streaming answer with generic observation data")
                                                
                                    except (json.JSONDecodeError, Exception) as e:
                                        # Not JSON or other error - try raw text enhancement
                                        obs_text = evt.get('content', '')
                                        if obs_text and not obs_text.startswith("ERROR") and len(obs_text) > 20:
                                            answer_content += f"\n\n📋 **Thông tin bổ sung:**\n{obs_text[:1500]}\n"
                                        logger.debug(f"Could not parse observation as JSON: {e}")
                        
                        # Only add footer if we actually used data
                        if has_observation_data:
                            answer_content += "\n\n📊 *Phân tích dựa trên dữ liệu thực từ database*"
                        event['content'] = answer_content
                    
                    yield event
                return
            else:
                # Câu hỏi hội thoại / không cần tool → bypass ReAct, gọi agent.answer() trực tiếp
                logger.info(f"Fast-path (no tool needed) for agent {agent_type.value}")
                result = await agent.answer(message, context, model_preference=model_preference)
                
                if isinstance(result, tuple):
                    response = result[0]
                    created_tasks = result[1]
                else:
                    response = result
                    created_tasks = []
                    
                yield {
                    "type": "answer",
                    "content": response,
                    "agent": agent_type.value,
                    "created_tasks": created_tasks
                }
                return
        
        # Fallback: Non-streaming response
        result = await agent.answer(message, context, model_preference=model_preference)
        
        if isinstance(result, tuple):
            response = result[0]
            created_tasks = result[1]
        else:
            response = result
            created_tasks = []
            
        yield {
            "type": "answer",
            "content": response,
            "agent": agent_type.value,
            "created_tasks": created_tasks
        }

# Global instances
student_agent_types = [
    AgentType.RAG,
    AgentType.ACADEMIC,
    AgentType.ANALYTICS,
    AgentType.SCHEDULE,
    AgentType.GENERAL,
]

lecturer_agent_types = [
    AgentType.RAG,
    AgentType.CONTENT,
    AgentType.ASSESSMENT,
    AgentType.CLASS_INSIGHTS,
    AgentType.ZALO_AGENT,
    AgentType.GENERAL,
]

multi_agent_system = MultiAgentOrchestrator(student_agent_types)
lecturer_multi_agent_system = MultiAgentOrchestrator(lecturer_agent_types)
