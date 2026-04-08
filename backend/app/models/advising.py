from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class AdvisingSession(Base):
    __tablename__ = "advising_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    advisor_id = Column(Integer, ForeignKey("lecturers.id"))
    session_type = Column(String(50))  # ai_chat, human_advising
    topic = Column(String(255))
    summary = Column(Text)
    ai_conversation = Column(Text)  # JSON string of conversation
    status = Column(String(20), default="open")  # open, closed
    created_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime)
    
    student = relationship("Student", back_populates="advising_sessions")
    advisor = relationship("Lecturer", back_populates="advising_sessions")

class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"))
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    notification_type = Column(String(50))  # reminder, warning, announcement, system
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    read_at = Column(DateTime)
    
    sender = relationship("User", foreign_keys=[sender_id], back_populates="notifications_sent")
    recipient = relationship("User", foreign_keys=[recipient_id], back_populates="notifications_received")
