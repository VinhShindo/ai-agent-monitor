from typing import Optional, List
from app.config import settings
from app.services.rag_service import rag_service
from app.services.openrouter_ai import openrouter_service

class GeminiAIService:
    def __init__(self):
        self.service = openrouter_service
    
    async def chat_student_advisor(
        self,
        message: str,
        student_info: dict,
        conversation_history: Optional[List[dict]] = None
    ) -> str:
        """AI cố vấn học tập cho sinh viên với RAG"""
        return await self.service.chat_student_advisor(message, student_info, conversation_history)
    
    async def chat_lecturer_assistant(
        self,
        message: str,
        lecturer_info: dict,
        context: Optional[dict] = None
    ) -> str:
        """AI trợ giảng cho giảng viên với RAG"""
        return await self.service.chat_lecturer_assistant(message, lecturer_info, context)
    
    async def analyze_student_risk(
        self,
        students_data: List[dict]
    ) -> dict:
        """Phân tích nguy cơ học vụ của sinh viên"""
        return await self.service.analyze_student_risk(students_data)
    
    async def staff_analytics_query(
        self,
        query: str,
        data_context: Optional[dict] = None
    ) -> dict:
        """AI phân tích dữ liệu cho staff"""
        return await self.service.staff_analytics_query(query, data_context)

gemini_service = GeminiAIService()
