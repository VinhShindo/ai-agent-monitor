"""
Quiz Router — Giảng viên upload tài liệu → AI gen câu hỏi → Sinh viên làm bài → Xếp hạng
"""
import json
import logging
import random
import re
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.quiz import (
    AttemptAnswer,
    AttemptStatus,
    Question,
    QuestionType,
    Quiz,
    QuizAttempt,
    QuizStatus,
)
from app.models.user import User
from app.services.auth import get_current_user
from app.services.openrouter_ai import openrouter_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/quiz", tags=["Quiz"])

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

ALLOWED_EXTENSIONS = {"pdf", "txt", "md", "docx"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def _require_lecturer_or_above(user: User) -> User:
    allowed = {"lecturer", "advisor", "staff", "admin"}
    if not user.role or user.role.name not in allowed:
        raise HTTPException(status_code=403, detail="Chỉ giảng viên trở lên mới có quyền này")
    return user


def _extract_text_from_upload(file: UploadFile, raw: bytes) -> str:
    """Trích text từ file upload. Hỗ trợ txt/md trực tiếp, PDF qua pdfminer."""
    filename = (file.filename or "").lower()
    if filename.endswith((".txt", ".md")):
        return raw.decode("utf-8", errors="ignore")
    if filename.endswith(".pdf"):
        try:
            from io import BytesIO
            from pdfminer.high_level import extract_text as pdf_extract
            return pdf_extract(BytesIO(raw))
        except ImportError:
            raise HTTPException(
                status_code=422,
                detail="Server chưa cài pdfminer.six — chỉ upload file .txt hoặc .md",
            )
    if filename.endswith(".docx"):
        try:
            from io import BytesIO
            import docx
            doc = docx.Document(BytesIO(raw))
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            raise HTTPException(
                status_code=422,
                detail="Server chưa cài python-docx — chỉ upload file .txt hoặc .md",
            )
    raise HTTPException(status_code=422, detail=f"Định dạng file không hỗ trợ: {filename}")


async def _ai_generate_questions(
    text: str,
    num_questions: int = 10,
    difficulty: str = "medium",
) -> List[dict]:
    """Gọi OpenRouter AI để sinh câu hỏi trắc nghiệm từ tài liệu."""
    # Cắt text nếu quá dài (tránh vượt context window)
    text_snippet = text[:12000]

    prompt = f"""Bạn là chuyên gia ra đề thi. Hãy tạo CHÍNH XÁC {num_questions} câu hỏi trắc nghiệm (mỗi câu có 4 lựa chọn A/B/C/D, 1 đáp án đúng) DỰA TRÊN nội dung tài liệu sau.

Mức độ: {difficulty} (easy=cơ bản, medium=hiểu vận dụng, hard=phân tích tổng hợp)

Tài liệu:
\"\"\"
{text_snippet}
\"\"\"

Trả về JSON THUẦN (không markdown, không giải thích thêm) theo cấu trúc:
{{
  "questions": [
    {{
      "question_text": "Câu hỏi...",
      "question_type": "multiple_choice",
      "options": [
        {{"key": "A", "text": "Lựa chọn A"}},
        {{"key": "B", "text": "Lựa chọn B"}},
        {{"key": "C", "text": "Lựa chọn C"}},
        {{"key": "D", "text": "Lựa chọn D"}}
      ],
      "correct_answers": ["A"],
      "explanation": "Vì...",
      "points": 1.0
    }}
  ]
}}"""

    try:
        raw = await openrouter_service.generate_content(
            prompt=prompt,
            temperature=0.4,
            max_tokens=4000,
            model_preference="fast",
        )
        # Strip markdown code fences if present
        raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
        raw = re.sub(r"\s*```$", "", raw.strip())
        data = json.loads(raw)
        return data.get("questions", [])
    except json.JSONDecodeError as e:
        logger.error(f"AI returned invalid JSON: {e}\nRaw: {raw[:500]}")
        raise HTTPException(status_code=500, detail="AI trả về dữ liệu không hợp lệ, thử lại")
    except Exception as e:
        logger.error(f"AI gen questions failed: {e}")
        raise HTTPException(status_code=500, detail=f"AI gặp lỗi: {str(e)}")


# ─────────────────────────────────────────────
# Schemas
# ─────────────────────────────────────────────

class OptionSchema(BaseModel):
    key: str
    text: str

class QuestionSchema(BaseModel):
    id: int
    question_text: str
    question_type: str
    options: List[OptionSchema]
    order_index: int
    points: float
    # Chỉ trả correct_answers khi review sau nộp
    correct_answers: Optional[List[str]] = None
    explanation: Optional[str] = None

class QuizListItem(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: str
    time_limit_minutes: int
    pass_score: float
    max_attempts: int
    question_count: int
    ai_generated: bool
    created_at: str
    course_section_id: Optional[int]
    my_best_score: Optional[float] = None
    my_attempt_count: int = 0

class QuizDetailSchema(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: str
    time_limit_minutes: int
    pass_score: float
    max_attempts: int
    shuffle_questions: bool
    shuffle_options: bool
    show_answer_after: bool
    ai_generated: bool
    source_document_name: Optional[str]
    questions: List[QuestionSchema]
    created_at: str

class CreateQuizManualRequest(BaseModel):
    title: str
    description: Optional[str] = None
    time_limit_minutes: int = 30
    pass_score: float = 50.0
    max_attempts: int = 3
    shuffle_questions: bool = True
    shuffle_options: bool = True
    show_answer_after: bool = True
    course_section_id: Optional[int] = None
    target_role: str = "student"
    questions: List[dict]  # raw question dicts from frontend

class SubmitAnswerRequest(BaseModel):
    question_id: int
    selected_answers: List[str]

class SubmitAttemptRequest(BaseModel):
    answers: List[SubmitAnswerRequest]
    time_spent_seconds: Optional[int] = None

class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    full_name: str
    student_code: Optional[str]
    best_score: float
    attempts: int
    best_time_seconds: Optional[int]
    submitted_at: str


# ─────────────────────────────────────────────
# Lecturer: Upload & AI gen
# ─────────────────────────────────────────────

@router.post("/generate-from-file")
async def generate_quiz_from_file(
    file: UploadFile = File(...),
    title: str = Form(...),
    num_questions: int = Form(default=10),
    difficulty: str = Form(default="medium"),
    time_limit_minutes: int = Form(default=30),
    pass_score: float = Form(default=50.0),
    max_attempts: int = Form(default=3),
    course_section_id: Optional[int] = Form(default=None),
    description: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Giảng viên upload file → AI tự động sinh câu hỏi → lưu DB dạng DRAFT"""
    _require_lecturer_or_above(current_user)

    raw = await file.read()
    if len(raw) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File quá lớn (tối đa 10MB)")

    text = _extract_text_from_upload(file, raw)
    if len(text.strip()) < 100:
        raise HTTPException(status_code=422, detail="Nội dung file quá ngắn để sinh câu hỏi")

    # Gọi AI
    ai_questions = await _ai_generate_questions(text, num_questions, difficulty)
    if not ai_questions:
        raise HTTPException(status_code=500, detail="AI không sinh được câu hỏi")

    # Lưu Quiz
    quiz = Quiz(
        title=title,
        description=description,
        created_by=current_user.id,
        course_section_id=course_section_id,
        source_document_name=file.filename,
        source_text=text[:20000],
        time_limit_minutes=time_limit_minutes,
        pass_score=pass_score,
        max_attempts=max_attempts,
        shuffle_questions=True,
        shuffle_options=True,
        show_answer_after=True,
        status=QuizStatus.DRAFT,
        ai_generated=True,
        ai_model_used=openrouter_service.models.get("fast"),
    )
    db.add(quiz)
    db.flush()

    for idx, q in enumerate(ai_questions):
        question = Question(
            quiz_id=quiz.id,
            question_text=q.get("question_text", ""),
            question_type=QuestionType(q.get("question_type", "multiple_choice")),
            options=q.get("options", []),
            correct_answers=q.get("correct_answers", []),
            explanation=q.get("explanation"),
            points=float(q.get("points", 1.0)),
            order_index=idx,
        )
        db.add(question)

    db.commit()
    db.refresh(quiz)

    return {
        "quiz_id": quiz.id,
        "title": quiz.title,
        "question_count": len(ai_questions),
        "status": quiz.status.value,
        "message": f"Đã tạo {len(ai_questions)} câu hỏi từ tài liệu. Kiểm tra và publish để sinh viên làm bài.",
    }


@router.post("/generate-from-text")
async def generate_quiz_from_text(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Giảng viên nhập thẳng text → AI sinh câu hỏi"""
    _require_lecturer_or_above(current_user)

    text = body.get("text", "").strip()
    if len(text) < 100:
        raise HTTPException(status_code=422, detail="Nội dung quá ngắn (tối thiểu 100 ký tự)")

    title = body.get("title", "Bộ đề tự động")
    num_questions = min(int(body.get("num_questions", 10)), 50)
    difficulty = body.get("difficulty", "medium")
    time_limit_minutes = int(body.get("time_limit_minutes", 30))
    pass_score = float(body.get("pass_score", 50.0))
    max_attempts = int(body.get("max_attempts", 3))
    course_section_id = body.get("course_section_id")
    description = body.get("description")

    ai_questions = await _ai_generate_questions(text, num_questions, difficulty)
    if not ai_questions:
        raise HTTPException(status_code=500, detail="AI không sinh được câu hỏi")

    quiz = Quiz(
        title=title,
        description=description,
        created_by=current_user.id,
        course_section_id=course_section_id,
        source_text=text[:20000],
        time_limit_minutes=time_limit_minutes,
        pass_score=pass_score,
        max_attempts=max_attempts,
        shuffle_questions=True,
        shuffle_options=True,
        show_answer_after=True,
        status=QuizStatus.DRAFT,
        ai_generated=True,
        ai_model_used=openrouter_service.models.get("fast"),
    )
    db.add(quiz)
    db.flush()

    for idx, q in enumerate(ai_questions):
        question = Question(
            quiz_id=quiz.id,
            question_text=q.get("question_text", ""),
            question_type=QuestionType(q.get("question_type", "multiple_choice")),
            options=q.get("options", []),
            correct_answers=q.get("correct_answers", []),
            explanation=q.get("explanation"),
            points=float(q.get("points", 1.0)),
            order_index=idx,
        )
        db.add(question)

    db.commit()
    db.refresh(quiz)

    return {
        "quiz_id": quiz.id,
        "title": quiz.title,
        "question_count": len(ai_questions),
        "status": quiz.status.value,
        "message": f"Đã tạo {len(ai_questions)} câu hỏi. Publish để sinh viên làm bài.",
    }


# ─────────────────────────────────────────────
# Lecturer: CRUD Quiz
# ─────────────────────────────────────────────

@router.get("/my-quizzes")
def get_my_quizzes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Giảng viên xem danh sách quiz đã tạo"""
    _require_lecturer_or_above(current_user)
    quizzes = db.query(Quiz).filter(Quiz.created_by == current_user.id).order_by(desc(Quiz.created_at)).all()
    result = []
    for q in quizzes:
        result.append({
            "id": q.id,
            "title": q.title,
            "description": q.description,
            "status": q.status.value,
            "time_limit_minutes": q.time_limit_minutes,
            "pass_score": q.pass_score,
            "max_attempts": q.max_attempts,
            "question_count": len(q.questions),
            "ai_generated": q.ai_generated,
            "source_document_name": q.source_document_name,
            "created_at": q.created_at.isoformat(),
            "attempt_count": len(q.attempts),
        })
    return result


@router.get("/{quiz_id}/detail-lecturer")
def get_quiz_detail_lecturer(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Giảng viên xem chi tiết quiz (kèm đáp án đúng)"""
    _require_lecturer_or_above(current_user)
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.created_by == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Không tìm thấy quiz")

    questions = []
    for q in quiz.questions:
        questions.append({
            "id": q.id,
            "question_text": q.question_text,
            "question_type": q.question_type.value,
            "options": q.options,
            "correct_answers": q.correct_answers,
            "explanation": q.explanation,
            "points": q.points,
            "order_index": q.order_index,
        })

    return {
        "id": quiz.id,
        "title": quiz.title,
        "description": quiz.description,
        "status": quiz.status.value,
        "time_limit_minutes": quiz.time_limit_minutes,
        "pass_score": quiz.pass_score,
        "max_attempts": quiz.max_attempts,
        "shuffle_questions": quiz.shuffle_questions,
        "shuffle_options": quiz.shuffle_options,
        "show_answer_after": quiz.show_answer_after,
        "ai_generated": quiz.ai_generated,
        "source_document_name": quiz.source_document_name,
        "questions": questions,
        "created_at": quiz.created_at.isoformat(),
    }


@router.patch("/{quiz_id}/publish")
def publish_quiz(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.created_by == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Không tìm thấy quiz")
    if not quiz.questions:
        raise HTTPException(status_code=422, detail="Quiz chưa có câu hỏi nào")
    quiz.status = QuizStatus.PUBLISHED
    db.commit()
    return {"message": "Đã publish quiz, sinh viên có thể làm bài"}


@router.patch("/{quiz_id}/close")
def close_quiz(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.created_by == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Không tìm thấy quiz")
    quiz.status = QuizStatus.CLOSED
    db.commit()
    return {"message": "Đã đóng quiz"}


@router.delete("/{quiz_id}")
def delete_quiz(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.created_by == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Không tìm thấy quiz")
    db.delete(quiz)
    db.commit()
    return {"message": "Đã xóa quiz"}


@router.put("/{quiz_id}/settings")
def update_quiz_settings(
    quiz_id: int,
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cập nhật cấu hình quiz (tên, thời gian, pass_score, …)"""
    _require_lecturer_or_above(current_user)
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.created_by == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Không tìm thấy quiz")

    for field in ["title", "description", "time_limit_minutes", "pass_score",
                  "max_attempts", "shuffle_questions", "shuffle_options", "show_answer_after"]:
        if field in body:
            setattr(quiz, field, body[field])

    db.commit()
    return {"message": "Đã cập nhật quiz"}


# ─────────────────────────────────────────────
# Student: làm bài
# ─────────────────────────────────────────────

@router.get("/available")
def get_available_quizzes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Sinh viên xem danh sách quiz đang mở"""
    quizzes = db.query(Quiz).filter(Quiz.status == QuizStatus.PUBLISHED).order_by(desc(Quiz.created_at)).all()
    result = []
    for q in quizzes:
        # Đếm lần đã làm
        attempt_count = db.query(QuizAttempt).filter(
            QuizAttempt.quiz_id == q.id,
            QuizAttempt.user_id == current_user.id,
            QuizAttempt.status == AttemptStatus.SUBMITTED,
        ).count()

        best = db.query(func.max(QuizAttempt.score)).filter(
            QuizAttempt.quiz_id == q.id,
            QuizAttempt.user_id == current_user.id,
            QuizAttempt.status == AttemptStatus.SUBMITTED,
        ).scalar()

        can_attempt = (q.max_attempts == 0) or (attempt_count < q.max_attempts)

        result.append({
            "id": q.id,
            "title": q.title,
            "description": q.description,
            "time_limit_minutes": q.time_limit_minutes,
            "pass_score": q.pass_score,
            "max_attempts": q.max_attempts,
            "question_count": len(q.questions),
            "ai_generated": q.ai_generated,
            "created_at": q.created_at.isoformat(),
            "my_attempt_count": attempt_count,
            "my_best_score": round(best, 1) if best is not None else None,
            "can_attempt": can_attempt,
        })
    return result


@router.post("/{quiz_id}/start")
def start_quiz_attempt(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bắt đầu làm bài — trả về quiz kèm câu hỏi (không có đáp án đúng)"""
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.status == QuizStatus.PUBLISHED).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz không tồn tại hoặc chưa mở")

    # Kiểm tra số lần làm
    done_count = db.query(QuizAttempt).filter(
        QuizAttempt.quiz_id == quiz_id,
        QuizAttempt.user_id == current_user.id,
        QuizAttempt.status == AttemptStatus.SUBMITTED,
    ).count()

    if quiz.max_attempts > 0 and done_count >= quiz.max_attempts:
        raise HTTPException(status_code=403, detail=f"Bạn đã sử dụng hết {quiz.max_attempts} lần làm bài")

    # Huỷ attempt đang dở (nếu có) của user này
    old = db.query(QuizAttempt).filter(
        QuizAttempt.quiz_id == quiz_id,
        QuizAttempt.user_id == current_user.id,
        QuizAttempt.status == AttemptStatus.IN_PROGRESS,
    ).first()
    if old:
        db.delete(old)
        db.flush()

    attempt = QuizAttempt(
        quiz_id=quiz_id,
        user_id=current_user.id,
        status=AttemptStatus.IN_PROGRESS,
        total_questions=len(quiz.questions),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    questions = list(quiz.questions)
    if quiz.shuffle_questions:
        random.shuffle(questions)

    q_list = []
    for q in questions:
        opts = list(q.options) if q.options else []
        if quiz.shuffle_options:
            random.shuffle(opts)
        q_list.append({
            "id": q.id,
            "question_text": q.question_text,
            "question_type": q.question_type.value,
            "options": opts,
            "order_index": q.order_index,
            "points": q.points,
        })

    return {
        "attempt_id": attempt.id,
        "quiz_id": quiz.id,
        "title": quiz.title,
        "time_limit_minutes": quiz.time_limit_minutes,
        "questions": q_list,
        "started_at": attempt.started_at.isoformat(),
    }


@router.post("/{quiz_id}/submit/{attempt_id}")
def submit_quiz_attempt(
    quiz_id: int,
    attempt_id: int,
    body: SubmitAttemptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Nộp bài thi"""
    attempt = db.query(QuizAttempt).filter(
        QuizAttempt.id == attempt_id,
        QuizAttempt.quiz_id == quiz_id,
        QuizAttempt.user_id == current_user.id,
        QuizAttempt.status == AttemptStatus.IN_PROGRESS,
    ).first()
    if not attempt:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt làm bài")

    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    questions = {q.id: q for q in quiz.questions}

    total_points = sum(q.points for q in questions.values())
    earned_points = 0.0
    correct_count = 0
    answered_ids = set()

    for ans in body.answers:
        q = questions.get(ans.question_id)
        if not q:
            continue
        answered_ids.add(ans.question_id)
        selected = set(ans.selected_answers)
        correct = set(q.correct_answers)
        is_correct = selected == correct
        pts = q.points if is_correct else 0.0
        earned_points += pts
        if is_correct:
            correct_count += 1
        db.add(AttemptAnswer(
            attempt_id=attempt_id,
            question_id=ans.question_id,
            selected_answers=ans.selected_answers,
            is_correct=is_correct,
            points_earned=pts,
        ))

    score_pct = round((earned_points / total_points * 100) if total_points else 0, 1)

    attempt.status = AttemptStatus.SUBMITTED
    attempt.score = score_pct
    attempt.raw_score = earned_points
    attempt.max_score = total_points
    attempt.correct_count = correct_count
    attempt.total_questions = len(questions)
    attempt.submitted_at = datetime.utcnow()
    if body.time_spent_seconds:
        attempt.time_spent_seconds = body.time_spent_seconds

    db.commit()
    db.refresh(attempt)

    result: dict = {
        "attempt_id": attempt_id,
        "score": score_pct,
        "correct_count": correct_count,
        "total_questions": len(questions),
        "passed": score_pct >= quiz.pass_score,
        "time_spent_seconds": attempt.time_spent_seconds,
    }

    if quiz.show_answer_after:
        answers_review = []
        for ans in attempt.answers:
            q = questions.get(ans.question_id)
            if q:
                answers_review.append({
                    "question_id": ans.question_id,
                    "question_text": q.question_text,
                    "selected_answers": ans.selected_answers,
                    "correct_answers": q.correct_answers,
                    "is_correct": ans.is_correct,
                    "explanation": q.explanation,
                    "points_earned": ans.points_earned,
                    "points_max": q.points,
                })
        result["answers_review"] = answers_review

    return result


@router.get("/{quiz_id}/my-attempts")
def get_my_attempts(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    attempts = db.query(QuizAttempt).filter(
        QuizAttempt.quiz_id == quiz_id,
        QuizAttempt.user_id == current_user.id,
        QuizAttempt.status == AttemptStatus.SUBMITTED,
    ).order_by(desc(QuizAttempt.submitted_at)).all()

    return [
        {
            "attempt_id": a.id,
            "score": a.score,
            "correct_count": a.correct_count,
            "total_questions": a.total_questions,
            "time_spent_seconds": a.time_spent_seconds,
            "submitted_at": a.submitted_at.isoformat() if a.submitted_at else None,
        }
        for a in attempts
    ]


# ─────────────────────────────────────────────
# Leaderboard
# ─────────────────────────────────────────────

@router.get("/{quiz_id}/leaderboard")
def get_leaderboard(
    quiz_id: int,
    limit: int = Query(default=20, ge=5, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Xếp hạng top sinh viên theo điểm cao nhất"""
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Không tìm thấy quiz")

    # Best score per user
    best_scores = (
        db.query(
            QuizAttempt.user_id,
            func.max(QuizAttempt.score).label("best_score"),
            func.count(QuizAttempt.id).label("attempt_count"),
        )
        .filter(
            QuizAttempt.quiz_id == quiz_id,
            QuizAttempt.status == AttemptStatus.SUBMITTED,
        )
        .group_by(QuizAttempt.user_id)
        .order_by(desc("best_score"))
        .limit(limit)
        .all()
    )

    result = []
    for rank, row in enumerate(best_scores, 1):
        user = db.query(User).filter(User.id == row.user_id).first()
        # Get best attempt's time_spent for tie-breaking display
        best_attempt = (
            db.query(QuizAttempt)
            .filter(
                QuizAttempt.quiz_id == quiz_id,
                QuizAttempt.user_id == row.user_id,
                QuizAttempt.score == row.best_score,
                QuizAttempt.status == AttemptStatus.SUBMITTED,
            )
            .order_by(QuizAttempt.time_spent_seconds)
            .first()
        )

        # Student code
        from app.models.student import Student
        student = db.query(Student).filter(Student.user_id == row.user_id).first()

        result.append({
            "rank": rank,
            "user_id": row.user_id,
            "full_name": user.full_name if user else "N/A",
            "student_code": student.student_code if student else None,
            "best_score": round(row.best_score, 1),
            "attempts": row.attempt_count,
            "best_time_seconds": best_attempt.time_spent_seconds if best_attempt else None,
            "submitted_at": best_attempt.submitted_at.isoformat() if best_attempt and best_attempt.submitted_at else None,
            "is_me": row.user_id == current_user.id,
        })

    # Thêm rank của current_user nếu chưa có trong top
    me_in_top = any(r["is_me"] for r in result)
    if not me_in_top:
        my_best = (
            db.query(func.max(QuizAttempt.score))
            .filter(QuizAttempt.quiz_id == quiz_id, QuizAttempt.user_id == current_user.id,
                    QuizAttempt.status == AttemptStatus.SUBMITTED)
            .scalar()
        )
        if my_best is not None:
            my_rank = (
                db.query(func.count(func.distinct(QuizAttempt.user_id)))
                .filter(
                    QuizAttempt.quiz_id == quiz_id,
                    QuizAttempt.status == AttemptStatus.SUBMITTED,
                )
                .scalar() or 0
            )
            result.append({
                "rank": my_rank,
                "user_id": current_user.id,
                "full_name": current_user.full_name or "Bạn",
                "student_code": None,
                "best_score": round(my_best, 1),
                "attempts": 0,
                "best_time_seconds": None,
                "submitted_at": None,
                "is_me": True,
            })

    return {
        "quiz_id": quiz_id,
        "quiz_title": quiz.title,
        "leaderboard": result,
    }


@router.get("/leaderboard/global")
def get_global_leaderboard(
    limit: int = Query(default=20, ge=5, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Top sinh viên toàn hệ thống — tổng điểm trên tất cả quiz"""
    rows = (
        db.query(
            QuizAttempt.user_id,
            func.avg(QuizAttempt.score).label("avg_score"),
            func.max(QuizAttempt.score).label("max_score"),
            func.count(QuizAttempt.id).label("total_attempts"),
            func.count(func.distinct(QuizAttempt.quiz_id)).label("quizzes_done"),
        )
        .filter(QuizAttempt.status == AttemptStatus.SUBMITTED)
        .group_by(QuizAttempt.user_id)
        .order_by(desc("avg_score"), desc("quizzes_done"))
        .limit(limit)
        .all()
    )

    result = []
    for rank, row in enumerate(rows, 1):
        user = db.query(User).filter(User.id == row.user_id).first()
        from app.models.student import Student
        student = db.query(Student).filter(Student.user_id == row.user_id).first()
        result.append({
            "rank": rank,
            "user_id": row.user_id,
            "full_name": user.full_name if user else "N/A",
            "student_code": student.student_code if student else None,
            "avg_score": round(row.avg_score, 1),
            "max_score": round(row.max_score, 1),
            "total_attempts": row.total_attempts,
            "quizzes_done": row.quizzes_done,
            "is_me": row.user_id == current_user.id,
        })

    return {"leaderboard": result}
