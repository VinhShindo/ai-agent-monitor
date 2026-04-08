from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class CourseFeedback(Base):
    __tablename__ = "course_feedbacks"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    section_id = Column(Integer, ForeignKey("course_sections.id"), nullable=False)
    rating = Column(Integer, nullable=False)          # 1–5
    content_rating = Column(Integer, nullable=True)   # Nội dung môn học 1-5
    teaching_rating = Column(Integer, nullable=True)  # Phương pháp giảng dạy 1-5
    comment = Column(Text, nullable=True)
    is_anonymous = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student")
    section = relationship("CourseSection")
