from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Date, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class ZaloGroup(Base):
    __tablename__ = "zalo_groups"
    
    id = Column(Integer, primary_key=True, index=True)
    zalo_group_id = Column(String(100), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    lecturer_id = Column(Integer, ForeignKey("lecturers.id"), nullable=False)
    course_code = Column(String(20))
    class_code = Column(String(20))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    lecturer = relationship("Lecturer", backref="zalo_groups")
    members = relationship("ZaloGroupMember", back_populates="group")
    messages = relationship("ZaloMessage", back_populates="group")
    events = relationship("ZaloEvent", back_populates="group")
    reminders = relationship("ZaloReminder", back_populates="group")


class ZaloGroupMember(Base):
    __tablename__ = "zalo_group_members"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("zalo_groups.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    zalo_user_id = Column(String(100))
    role = Column(String(20), default="member")
    joined_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    group = relationship("ZaloGroup", back_populates="members")
    student = relationship("Student", backref="zalo_memberships")


class ZaloMessage(Base):
    __tablename__ = "zalo_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("zalo_groups.id"), nullable=False)
    sender_zalo_id = Column(String(100))
    sender_name = Column(String(255))
    content = Column(Text, nullable=False)
    message_type = Column(String(20), default="text")
    message_metadata = Column(JSON)
    is_from_student = Column(Boolean, default=True)
    extracted_events = Column(JSON)
    extracted_deadlines = Column(JSON)
    extracted_schedule = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    group = relationship("ZaloGroup", back_populates="messages")


class ZaloEvent(Base):
    __tablename__ = "zalo_events"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("zalo_groups.id"), nullable=False)
    title = Column(String(255), nullable=False)
    event_type = Column(String(50))
    event_date = Column(Date, nullable=False)
    event_time = Column(String(20))
    description = Column(Text)
    
    # New fields for reminders
    remind_before_minutes = Column(Integer, default=60)  # Nhắc trước bao nhiêu phút
    recurrence = Column(String(20), default="once")  # once, daily, weekly, monthly
    
    reminder_sent = Column(Boolean, default=False)
    reminder_1day = Column(Boolean, default=False)
    reminder_1hour = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    group = relationship("ZaloGroup", back_populates="events")


class ZaloReminder(Base):
    __tablename__ = "zalo_reminders"
    
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("zalo_groups.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("zalo_events.id"))
    title = Column(String(255), nullable=False)
    remind_at = Column(DateTime, nullable=False)
    message = Column(Text)
    sent = Column(Boolean, default=False)
    sent_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    group = relationship("ZaloGroup", back_populates="reminders")
    event = relationship("ZaloEvent", backref="reminders")


class ZaloAgentSession(Base):
    __tablename__ = "zalo_agent_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    lecturer_id = Column(Integer, ForeignKey("lecturers.id"), nullable=False)
    group_id = Column(Integer, ForeignKey("zalo_groups.id"))
    session_type = Column(String(50), default="chat")
    status = Column(String(20), default="active")
    last_message_at = Column(DateTime)
    memory_context = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    lecturer = relationship("Lecturer", backref="zalo_sessions")
    group = relationship("ZaloGroup", backref="agent_sessions")