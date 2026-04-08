"""Quiz models: Quiz, Question, QuizAttempt, AttemptAnswer"""
from datetime import datetime
import enum

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime,
    ForeignKey, Float, JSON, Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from app.database import Base


class QuizStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CLOSED = "closed"


class QuestionType(str, enum.Enum):
    MULTIPLE_CHOICE = "multiple_choice"  # 1 đáp án đúng
    MULTI_SELECT = "multi_select"        # nhiều đáp án đúng
    TRUE_FALSE = "true_false"


class AttemptStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)

    # Người tạo (giảng viên/admin/staff)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Liên kết môn học / lớp học phần (tuỳ chọn)
    course_section_id = Column(Integer, ForeignKey("course_sections.id"), nullable=True)

    # Nguồn tài liệu AI gen (lưu tên file / text)
    source_document_name = Column(String(500), nullable=True)
    source_text = Column(Text, nullable=True)          # raw text extracted from file

    # Cấu hình
    time_limit_minutes = Column(Integer, default=30)   # 0 = không giới hạn
    pass_score = Column(Float, default=50.0)           # % để đạt
    max_attempts = Column(Integer, default=3)          # 0 = không giới hạn
    shuffle_questions = Column(Boolean, default=True)
    shuffle_options = Column(Boolean, default=True)
    show_answer_after = Column(Boolean, default=True)  # hiện đáp án sau khi nộp

    status = Column(SAEnum(QuizStatus), default=QuizStatus.DRAFT, nullable=False)

    # Target: ai được làm (null = tất cả sinh viên)
    target_role = Column(String(50), default="student")

    # AI generation metadata
    ai_model_used = Column(String(100), nullable=True)
    ai_generated = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    course_section = relationship("CourseSection", foreign_keys=[course_section_id])
    questions = relationship("Question", back_populates="quiz", cascade="all, delete-orphan", order_by="Question.order_index")
    attempts = relationship("QuizAttempt", back_populates="quiz", cascade="all, delete-orphan")


class Question(Base):
    __tablename__ = "quiz_questions"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)

    question_text = Column(Text, nullable=False)
    question_type = Column(SAEnum(QuestionType), default=QuestionType.MULTIPLE_CHOICE, nullable=False)
    order_index = Column(Integer, default=0)

    # Options stored as JSON list: [{"key":"A","text":"..."},...]
    options = Column(JSON, nullable=False)

    # Correct answers: list of keys e.g. ["A"] or ["A","C"]
    correct_answers = Column(JSON, nullable=False)

    explanation = Column(Text, nullable=True)   # giải thích đáp án đúng
    points = Column(Float, default=1.0)         # điểm của câu hỏi

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    quiz = relationship("Quiz", back_populates="questions")
    attempt_answers = relationship("AttemptAnswer", back_populates="question")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    status = Column(SAEnum(AttemptStatus), default=AttemptStatus.IN_PROGRESS, nullable=False)

    score = Column(Float, nullable=True)               # % điểm (0-100)
    raw_score = Column(Float, nullable=True)           # tổng điểm đạt được
    max_score = Column(Float, nullable=True)           # tổng điểm tối đa
    correct_count = Column(Integer, nullable=True)
    total_questions = Column(Integer, nullable=True)

    started_at = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime, nullable=True)
    time_spent_seconds = Column(Integer, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    quiz = relationship("Quiz", back_populates="attempts")
    user = relationship("User", foreign_keys=[user_id])
    answers = relationship("AttemptAnswer", back_populates="attempt", cascade="all, delete-orphan")


class AttemptAnswer(Base):
    __tablename__ = "quiz_attempt_answers"

    id = Column(Integer, primary_key=True, index=True)
    attempt_id = Column(Integer, ForeignKey("quiz_attempts.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("quiz_questions.id"), nullable=False)

    selected_answers = Column(JSON, nullable=False, default=list)  # list of keys
    is_correct = Column(Boolean, nullable=True)
    points_earned = Column(Float, default=0.0)

    # Relationships
    attempt = relationship("QuizAttempt", back_populates="answers")
    question = relationship("Question", back_populates="attempt_answers")
