"""
Advisor Scheduling Models
For managing advisor-student meetings and office hours
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Enum as SQLEnum, Time
from sqlalchemy.orm import relationship
from datetime import datetime, time
import enum

from app.database import Base


class MeetingStatus(enum.Enum):
    """Meeting lifecycle status"""
    SCHEDULED = "scheduled"  # Meeting scheduled
    CONFIRMED = "confirmed"  # Both parties confirmed
    IN_PROGRESS = "in_progress"  # Currently happening
    COMPLETED = "completed"  # Meeting finished
    CANCELLED = "cancelled"  # Cancelled by either party
    NO_SHOW = "no_show"  # Student didn't show up


class SlotStatus(enum.Enum):
    """Advisor time slot status"""
    AVAILABLE = "available"  # Open for booking
    BOOKED = "booked"  # Booked by a student
    BLOCKED = "blocked"  # Advisor unavailable
    PAST = "past"  # Time slot has passed


class AdvisorSchedule(Base):
    """
    Advisor's weekly schedule template
    Defines regular availability (office hours)
    """
    __tablename__ = "advisor_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    lecturer_id = Column(Integer, ForeignKey("lecturers.id"), nullable=False)
    
    # Day and time
    day_of_week = Column(Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time = Column(Time, nullable=False)  # e.g., 14:00
    end_time = Column(Time, nullable=False)  # e.g., 16:00
    
    # Meeting settings
    slot_duration = Column(Integer, default=30)  # minutes per meeting
    buffer_time = Column(Integer, default=5)  # minutes between meetings
    max_bookings_per_slot = Column(Integer, default=1)  # Usually 1-on-1
    
    # Location
    location = Column(String(200))  # Office room or online link
    meeting_mode = Column(String(20), default="in_person")  # in_person, online, hybrid
    
    # Active period
    effective_from = Column(DateTime, default=datetime.utcnow)
    effective_until = Column(DateTime)  # NULL = indefinite
    
    is_active = Column(Boolean, default=True)
    
    # Relationships
    lecturer = relationship("Lecturer", back_populates="schedules")
    
    def __repr__(self):
        return f"<AdvisorSchedule lecturer={self.lecturer_id} day={self.day_of_week} {self.start_time}-{self.end_time}>"


class MeetingSlot(Base):
    """
    Individual meeting time slots
    Generated from AdvisorSchedule or created ad-hoc
    """
    __tablename__ = "meeting_slots"
    
    id = Column(Integer, primary_key=True, index=True)
    schedule_id = Column(Integer, ForeignKey("advisor_schedules.id"))  # NULL if ad-hoc
    lecturer_id = Column(Integer, ForeignKey("lecturers.id"), nullable=False)
    
    # Specific date and time
    date = Column(DateTime, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    
    # Status
    status = Column(SQLEnum(SlotStatus), default=SlotStatus.AVAILABLE, index=True)
    
    # Booking details
    booked_by = Column(Integer, ForeignKey("students.id"))
    booked_at = Column(DateTime)
    
    # Meeting info
    meeting_mode = Column(String(20), default="in_person")
    location = Column(String(200))
    meeting_link = Column(String(500))  # For online meetings
    
    # Notes
    notes = Column(Text)  # Advisor notes about this slot
    
    # Relationships
    schedule = relationship("AdvisorSchedule", foreign_keys=[schedule_id])
    lecturer = relationship("Lecturer", foreign_keys=[lecturer_id])
    student = relationship("Student", foreign_keys=[booked_by], back_populates="meeting_slots")
    booking = relationship("AdvisingMeeting", back_populates="slot", uselist=False)
    
    def __repr__(self):
        return f"<MeetingSlot {self.date.date()} {self.start_time}-{self.end_time} {self.status.value}>"


class AdvisingMeeting(Base):
    """
    Actual advising meeting record
    Created when a slot is booked
    """
    __tablename__ = "advising_meetings"
    
    id = Column(Integer, primary_key=True, index=True)
    slot_id = Column(Integer, ForeignKey("meeting_slots.id"), unique=True, nullable=False)
    
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    lecturer_id = Column(Integer, ForeignKey("lecturers.id"), nullable=False)
    
    # Meeting details
    status = Column(SQLEnum(MeetingStatus), default=MeetingStatus.SCHEDULED, index=True)
    
    # Purpose
    meeting_type = Column(String(50))  # academic_advising, career_counseling, project_review, etc.
    topic = Column(String(300))  # What student wants to discuss
    student_notes = Column(Text)  # Student's notes/questions
    
    # Confirmation
    student_confirmed = Column(Boolean, default=False)
    advisor_confirmed = Column(Boolean, default=False)
    
    # Reminders
    reminder_sent_at = Column(DateTime)  # Last reminder sent
    reminder_count = Column(Integer, default=0)
    
    # Attendance
    student_attended = Column(Boolean)
    check_in_time = Column(DateTime)  # When student checked in
    check_out_time = Column(DateTime)  # When meeting ended
    actual_duration = Column(Integer)  # Actual duration in minutes
    
    # Meeting outcomes
    advisor_notes = Column(Text)  # Advisor's notes after meeting
    action_items = Column(Text)  # JSON: list of action items
    follow_up_required = Column(Boolean, default=False)
    follow_up_date = Column(DateTime)
    
    # Ratings
    student_rating = Column(Integer)  # 1-5 stars
    student_feedback = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    slot = relationship("MeetingSlot", back_populates="booking")
    student = relationship("Student", back_populates="advising_meetings")
    lecturer = relationship("Lecturer", back_populates="advising_meetings")
    
    def __repr__(self):
        return f"<AdvisingMeeting student={self.student_id} lecturer={self.lecturer_id} status={self.status.value}>"


# Add relationships to existing models
# These should be added to the respective model files:

# In app/models/student.py - add to Student class:
# meeting_slots = relationship("MeetingSlot", back_populates="student", foreign_keys=[MeetingSlot.booked_by])
# advising_meetings = relationship("AdvisingMeeting", back_populates="student")

# In app/models/lecturer.py - add to Lecturer class:
# schedules = relationship("AdvisorSchedule", back_populates="lecturer")
# advising_meetings = relationship("AdvisingMeeting", back_populates="lecturer")
