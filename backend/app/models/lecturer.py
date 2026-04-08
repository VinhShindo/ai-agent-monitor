from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Lecturer(Base):
    __tablename__ = "lecturers"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    lecturer_code = Column(String(20), unique=True, nullable=False)
    department = Column(String(255))
    title = Column(String(100))  # ThS, TS, PGS, GS
    specialization = Column(String(255))
    is_advisor = Column(Boolean, default=False)  # Có phải CVHT không
    
    user = relationship("User", back_populates="lecturer")
    sections = relationship("CourseSection", back_populates="lecturer")
    advised_classes = relationship("ClassAdmin", back_populates="advisor")
    advising_sessions = relationship("AdvisingSession", back_populates="advisor")
    schedules = relationship("AdvisorSchedule", back_populates="lecturer")  # Weekly office hours
    advising_meetings = relationship("AdvisingMeeting", back_populates="lecturer")  # Meeting records
