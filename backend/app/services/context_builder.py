"""
Context Builder - Centralized context management for all agents
Ensures consistent context across ReAct, Planning, and Specialized agents
"""
from typing import Dict, Optional, List
from dataclasses import dataclass


@dataclass
class AgentContext:
    """Standardized context structure for all agents"""
    # User info
    user_id: int
    user_role: str  # student, lecturer, staff, admin
    
    # Student-specific (if applicable)
    student_info: Optional[Dict] = None
    
    # Lecturer-specific (if applicable)
    lecturer_info: Optional[Dict] = None
    
    # Personalization
    active_goals: Optional[List[Dict]] = None
    long_term_memories: Optional[List[str]] = None
    conversation_summary: Optional[str] = None
    conversation_history: Optional[List[Dict]] = None
    
    # RAG
    relevant_documents: Optional[List[Dict]] = None
    
    # Other
    current_datetime: Optional[str] = None
    metadata: Optional[Dict] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for backward compatibility"""
        result = {
            'user_id': self.user_id,
            'user_role': self.user_role,
        }
        
        if self.student_info:
            result['student_info'] = self.student_info
        if self.lecturer_info:
            result['lecturer_info'] = self.lecturer_info
        if self.active_goals:
            result['active_goals'] = self.active_goals
        if self.long_term_memories:
            result['long_term_memories'] = self.long_term_memories
        if self.conversation_summary:
            result['conversation_summary'] = self.conversation_summary
        if self.conversation_history:
            result['conversation_history'] = self.conversation_history
        if self.relevant_documents:
            result['relevant_documents'] = self.relevant_documents
        if self.current_datetime:
            result['current_datetime'] = self.current_datetime
        if self.metadata:
            result['metadata'] = self.metadata
        
        return result


class ContextBuilder:
    """Builder for creating standardized agent contexts"""
    
    @staticmethod
    def build_student_context(
        student_id: int, 
        student_info: Dict,
        goals: Optional[List[Dict]] = None,
        memories: Optional[List[str]] = None,
        conversation_summary: Optional[str] = None,
        conversation_history: Optional[List[Dict]] = None
    ) -> AgentContext:
        """Build context for student interactions"""
        return AgentContext(
            user_id=student_id,
            user_role='student',
            student_info=student_info,
            active_goals=goals,
            long_term_memories=memories,
            conversation_summary=conversation_summary,
            conversation_history=conversation_history
        )
    
    @staticmethod
    def build_lecturer_context(
        lecturer_id: int,
        lecturer_info: Dict,
        memories: Optional[List[str]] = None,
        conversation_summary: Optional[str] = None
    ) -> AgentContext:
        """Build context for lecturer interactions"""
        return AgentContext(
            user_id=lecturer_id,
            user_role='lecturer',
            lecturer_info=lecturer_info,
            long_term_memories=memories,
            conversation_summary=conversation_summary
        )
    
    @staticmethod
    def format_context_for_prompt(context: AgentContext, include_goals: bool = True, 
                                   include_memory: bool = True, include_summary: bool = True,
                                   include_history: bool = True) -> str:
        """
        Format context into a prompt-ready string
        
        Args:
            context: AgentContext object
            include_goals: Whether to include goals section
            include_memory: Whether to include memory section
            include_summary: Whether to include conversation summary
            include_history: Whether to include recent conversation messages
            
        Returns:
            Formatted context string ready for prompt injection
        """
        parts = []
        
        # Thêm thông tin Thời gian hiện tại vào đầu Context
        import datetime
        now = datetime.datetime.now()
        
        # Lấy thứ trong tuần (Tiếng Việt)
        weekdays = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
        current_weekday = weekdays[now.weekday()]
        
        time_block = f"""🕒 THỜI GIAN HỆ THỐNG HIỆN TẠI (QUAN TRỌNG):
- Hôm nay là: {current_weekday}, ngày {now.strftime('%d/%m/%Y')}
- Giờ hiện tại: {now.strftime('%H:%M:%S')}
→ Hãy tự động tính toán "ngày mai", "tuần sau", "chiều nay" dựa trên thời gian thực tế này mà KHÔNG cần hỏi lại người dùng."""
        parts.append(time_block)
        
        # User info section
        if context.student_info:
            info = context.student_info
            user_block = f"""THÔNG TIN SINH VIÊN:
- Student ID: {info.get('student_id')} (dùng cho tool calls)
- Mã SV: {info.get('student_code', 'N/A')}
- Họ tên: {info.get('full_name', 'N/A')}
- Ngành: {info.get('major', 'N/A')}
- Khóa: {info.get('cohort', 'N/A')}
- GPA: {info.get('gpa_4', 0)}/4.0 ({info.get('gpa_10', 0)}/10)
- Tín chỉ: {info.get('credits_earned', 0)}/{info.get('credits_required', 0)}
- Học kỳ hiện tại: {info.get('current_semester', 'N/A')}
- Tình trạng: {info.get('academic_status', 'N/A')}"""
            parts.append(user_block)
        
        elif context.lecturer_info:
            info = context.lecturer_info
            user_block = f"""THÔNG TIN GIẢNG VIÊN:
- Lecturer ID: {info.get('lecturer_id')} (dùng cho tool calls)
- Mã GV: {info.get('lecturer_code', 'N/A')}
- Họ tên: {info.get('full_name', 'N/A')}
- Khoa: {info.get('department', 'N/A')}
- Chức vụ: {info.get('position', 'N/A')}"""
            parts.append(user_block)
        
        # Goals section
        if include_goals and context.active_goals:
            goals_lines = ["🎯 MỤC TIÊU CÁ NHÂN:"]
            for goal in context.active_goals:
                line = f"- {goal.get('title')}"
                if goal.get('progress'):
                    line += f" (Tiến độ: {goal['progress']}%)"
                if goal.get('deadline'):
                    line += f", Deadline: {goal['deadline']}"
                goals_lines.append(line)
            goals_lines.append("→ Hãy cân nhắc các mục tiêu trên khi tư vấn.")
            parts.append("\n".join(goals_lines))
        
        # Memory section
        if include_memory and context.long_term_memories:
            memory_lines = ["🧠 BỘ NHỚ VỀ NGƯỜI DÙNG NÀY:"]
            for mem in context.long_term_memories[:5]:  # Top 5 most relevant
                memory_lines.append(f"- {mem}")
            memory_lines.append("→ Sử dụng thông tin này để cá nhân hóa câu trả lời.")
            parts.append("\n".join(memory_lines))
        
        # Conversation summary section
        if include_summary and context.conversation_summary:
            summary_block = f"""💬 TÓM TẮT HỘI THOẠI TRƯỚC:
{context.conversation_summary}"""
            parts.append(summary_block)
        
        # Recent conversation history section (last 6 messages = 3 turns)
        if include_history and context.conversation_history:
            recent = context.conversation_history[-6:]
            history_lines = ["📝 LỊCH SỬ HỘI THOẠI GẦN ĐÂY:"]
            for msg in recent:
                role = msg.get("role", "user")
                content = msg.get("content", "")[:600]  # cap per message
                label = "👤 Sinh viên" if role == "user" else "🤖 Trợ lý"
                history_lines.append(f"{label}: {content}")
            history_lines.append("→ Dựa vào lịch sử trên để trả lời câu hỏi hiện tại một cách nhất quán.")
            parts.append("\n".join(history_lines))
        
        return "\n\n".join(parts) if parts else ""
    
    @staticmethod
    def extract_from_dict(context_dict: Dict) -> AgentContext:
        """
        Extract AgentContext from dictionary (backward compatibility)
        
        Args:
            context_dict: Legacy context dictionary
            
        Returns:
            AgentContext object
        """
        # Determine user role
        user_role = context_dict.get('user_role', 'student')
        
        # Extract user ID
        if 'student_info' in context_dict:
            user_id = context_dict['student_info'].get('student_id', 0)
        elif 'lecturer_info' in context_dict:
            user_id = context_dict['lecturer_info'].get('lecturer_id', 0)
        else:
            user_id = context_dict.get('user_id', 0)
        
        return AgentContext(
            user_id=user_id,
            user_role=user_role,
            student_info=context_dict.get('student_info'),
            lecturer_info=context_dict.get('lecturer_info'),
            active_goals=context_dict.get('active_goals'),
            long_term_memories=context_dict.get('long_term_memories'),
            conversation_summary=context_dict.get('conversation_summary'),
            conversation_history=context_dict.get('conversation_history'),
            relevant_documents=context_dict.get('relevant_documents'),
            current_datetime=context_dict.get('current_datetime'),
            metadata=context_dict.get('metadata')
        )


# Create global instance
context_builder = ContextBuilder()
