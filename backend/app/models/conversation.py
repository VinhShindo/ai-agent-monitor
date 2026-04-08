from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    DateTime,
    JSON,
    Float,
    Boolean,
)
from sqlalchemy.orm import relationship

from app.database import Base


class ConversationSession(Base):
    __tablename__ = "conversation_sessions"

    id = Column(Integer, primary_key=True, index=True)
    advising_session_id = Column(Integer, ForeignKey("advising_sessions.id"))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    lecturer_id = Column(Integer, ForeignKey("lecturers.id"))
    role = Column(String(50), nullable=False)
    title = Column(String(255))
    status = Column(String(20), default="open")
    summary = Column(Text)
    summary_token_count = Column(Integer, default=0)
    last_activity_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    session_metadata = Column(JSON)

    user = relationship("User")
    advising_session = relationship("AdvisingSession", backref="conversation_session", uselist=False)
    messages = relationship(
        "ConversationMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ConversationMessage.created_at",
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversation_sessions.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    agent_type = Column(String(50))
    agent_name = Column(String(100))
    message_metadata = Column(JSON)
    token_count = Column(Integer, default=0)
    is_compacted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    conversation = relationship("ConversationSession", back_populates="messages")


class UserMemory(Base):
    __tablename__ = "user_memories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    tags = Column(String(255))
    confidence = Column(Float, default=0.5)
    source_message_id = Column(Integer, ForeignKey("conversation_messages.id"))
    embedding = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User")
    source_message = relationship("ConversationMessage")


class EpisodicMemory(Base):
    __tablename__ = "episodic_memories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = Column(Integer, ForeignKey("conversation_sessions.id"))
    content = Column(Text, nullable=False)
    importance = Column(Float, default=0.5)
    embedding = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    memory_metadata = Column(JSON)

    user = relationship("User")
    conversation = relationship("ConversationSession")


OptionalConversationSession = Optional[ConversationSession]
