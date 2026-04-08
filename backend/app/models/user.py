from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class RoleEnum(str, enum.Enum):
    ADMIN = "admin"
    STAFF = "staff"
    LECTURER = "lecturer"
    ADVISOR = "advisor"
    STUDENT = "student"

class Role(Base):
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255))
    
    users = relationship("User", back_populates="role")

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    phone = Column(String(20))
    zalo_phone = Column(String(20), default="0123456789")  # Số Zalo để add vào nhóm
    avatar_url = Column(String(500))  # URL ảnh đại diện
    is_active = Column(Boolean, default=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    role = relationship("Role", back_populates="users")
    student = relationship("Student", back_populates="user", uselist=False)
    lecturer = relationship("Lecturer", back_populates="user", uselist=False)
    
    notifications_sent = relationship("Notification", foreign_keys="Notification.sender_id", back_populates="sender")
    notifications_received = relationship("Notification", foreign_keys="Notification.recipient_id", back_populates="recipient")


class LoginHistory(Base):
    """Lịch sử đăng nhập"""
    __tablename__ = "login_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    ip_address = Column(String(50))
    user_agent = Column(String(500))
    login_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default="success")  # success, failed

    user = relationship("User", foreign_keys=[user_id])
