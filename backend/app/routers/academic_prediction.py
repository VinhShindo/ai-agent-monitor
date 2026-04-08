from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.student import Student
from app.models.user import User
from app.services.academic_prediction_service import AcademicPredictionService
from app.services.auth import get_current_user

router = APIRouter(prefix="/ai/academic", tags=["AI Academic Prediction"])


def _normalize_student_code(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch.isalnum())


def _resolve_student_id(
    db: Session,
    current_user: User,
    student_id: Optional[int],
) -> int:
    role = current_user.role.name if current_user.role else ""

    if role == "student":
        if not current_user.student:
            raise HTTPException(status_code=404, detail="Student profile not found")
        own_id = current_user.student.id
        if student_id is not None and student_id != own_id:
            raise HTTPException(status_code=403, detail="Students can only access their own prediction")
        return own_id

    if student_id is None:
        raise HTTPException(status_code=400, detail="student_id is required for non-student roles")

    exists = db.query(Student.id).filter(Student.id == student_id).first()
    if not exists:
        raise HTTPException(status_code=404, detail="Student not found")
    return student_id


def _resolve_student_code(
    db: Session,
    current_user: User,
    student_code: str,
) -> int:
    role = current_user.role.name if current_user.role else ""
    requested = student_code.strip()
    normalized_requested = _normalize_student_code(requested)

    if role == "student":
        if not current_user.student:
            raise HTTPException(status_code=404, detail="Student profile not found")
        own_code = (current_user.student.student_code or "").strip()
        if _normalize_student_code(own_code) != normalized_requested:
            raise HTTPException(status_code=403, detail="Students can only access their own prediction")
        return current_user.student.id

    target = db.query(Student.id).filter(Student.student_code == requested).first()
    if not target:
        target = db.query(Student.id).filter(Student.student_code.ilike(requested)).first()

    if not target and normalized_requested:
        candidates = db.query(Student.id, Student.student_code).all()
        for sid, code in candidates:
            if _normalize_student_code(code or "") == normalized_requested:
                target = (sid,)
                break

    if not target:
        raise HTTPException(status_code=404, detail="Student not found")
    return int(target[0])


@router.get("/predictions/me")
async def get_my_academic_prediction(
    term_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_student_id = _resolve_student_id(db, current_user, student_id=None)
    service = AcademicPredictionService(db)

    try:
        return service.run_full_ai_analysis(target_student_id, term_id=term_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc


@router.get("/predictions/{student_id}")
async def get_student_academic_prediction(
    student_id: int,
    term_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_student_id = _resolve_student_id(db, current_user, student_id=student_id)
    service = AcademicPredictionService(db)

    try:
        return service.run_full_ai_analysis(target_student_id, term_id=term_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc


@router.get("/predictions/by-code/{student_code}")
async def get_student_academic_prediction_by_code(
    student_code: str,
    term_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_student_id = _resolve_student_code(db, current_user, student_code=student_code)
    service = AcademicPredictionService(db)

    try:
        return service.run_full_ai_analysis(target_student_id, term_id=term_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc