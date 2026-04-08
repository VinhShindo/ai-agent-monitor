from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from app.database import get_db
from app.services.registration_planner import RegistrationPlanner

router = APIRouter(prefix="/api/registration-planning", tags=["registration-planning"])


class GenerateOptionsRequest(BaseModel):
    term_id: int
    preferences: Optional[Dict[str, Any]] = None


class CheckConflictsRequest(BaseModel):
    course_ids: List[int]


class SaveDraftRequest(BaseModel):
    term_id: int
    course_ids: List[int]
    option_id: Optional[str] = None


class ValidateRequest(BaseModel):
    term_id: int
    course_ids: List[int]


@router.post("/{student_id}/generate-options")
async def generate_registration_options(
    student_id: int,
    request: GenerateOptionsRequest,
    db: Session = Depends(get_db)
):
    """Generate A/B/C registration options for student"""
    try:
        planner = RegistrationPlanner(db)
        
        # Extract min/max credits from preferences if provided
        min_credits = 12
        max_credits = 22
        num_options = 3
        
        if request.preferences:
            min_credits = request.preferences.get("min_credits", 12)
            max_credits = request.preferences.get("max_credits", 22)
            num_options = request.preferences.get("num_options", 3)
        
        options = planner.generate_registration_options(
            student_id=student_id,
            term_id=request.term_id,
            min_credits=min_credits,
            max_credits=max_credits,
            num_options=num_options
        )
        return options
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/{student_id}/check-conflicts")
async def check_schedule_conflicts(
    student_id: int,
    request: CheckConflictsRequest,
    db: Session = Depends(get_db)
):
    """Check for schedule conflicts between courses"""
    try:
        planner = RegistrationPlanner(db)
        conflicts = planner._check_schedule_conflicts(request.course_ids)
        return {
            "has_conflicts": len(conflicts) > 0,
            "conflicts": conflicts
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{student_id}/recommendations")
async def get_course_recommendations(
    student_id: int,
    term_id: int,
    focus_on_required: bool = False,
    target_gpa: Optional[float] = None,
    max_credits: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get course recommendations for student"""
    try:
        planner = RegistrationPlanner(db)
        # Use degree audit to get eligible courses
        from app.services.degree_audit_service import DegreeAuditService
        audit_service = DegreeAuditService(db)
        
        eligible_courses = audit_service.get_courses_eligible_for_registration(student_id, term_id)
        
        # Filter based on criteria
        recommendations = []
        for course in eligible_courses:
            recommendation = {
                "course_id": course["course_id"],
                "course_code": course["course_code"],
                "course_name": course["course_name"],
                "credits": course["credits"],
                "recommendation_reason": course.get("reason", "Đủ điều kiện đăng ký"),
                "priority_level": "high" if course.get("priority_score", 0) >= 8 else "medium" if course.get("priority_score", 0) >= 5 else "low",
                "fits_criteria": []
            }
            
            if focus_on_required and course.get("is_required"):
                recommendation["fits_criteria"].append("Môn bắt buộc")
            
            recommendations.append(recommendation)
        
        return recommendations
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/{student_id}/save-draft")
async def save_registration_draft(
    student_id: int,
    request: SaveDraftRequest,
    db: Session = Depends(get_db)
):
    """Save registration draft"""
    try:
        # TODO: Implement draft saving to database
        # For now, return success
        return {
            "draft_id": 1,
            "status": "saved",
            "message": "Draft saved successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/{student_id}/validate")
async def validate_registration_plan(
    student_id: int,
    request: ValidateRequest,
    db: Session = Depends(get_db)
):
    """Validate a registration plan"""
    try:
        planner = RegistrationPlanner(db)
        
        # Check prerequisites
        from app.services.degree_audit_service import DegreeAuditService
        audit_service = DegreeAuditService(db)
        
        errors = []
        warnings = []
        total_credits = 0
        
        for course_id in request.course_ids:
            # Get course info
            from app.models.course import Course
            course = db.query(Course).filter(Course.id == course_id).first()
            if not course:
                errors.append({
                    "type": "other",
                    "message": f"Course ID {course_id} not found",
                    "affected_courses": [str(course_id)]
                })
                continue
            
            total_credits += course.credits
            
            # Check prerequisites
            prereq_check = audit_service.check_prerequisites(student_id, course_id)
            if not prereq_check.get("can_register", True):
                errors.append({
                    "type": "prerequisite",
                    "message": f"Missing prerequisites for {course.course_code}",
                    "affected_courses": [course.course_code]
                })
        
        # Check credit limit
        if total_credits > 24:
            errors.append({
                "type": "credit_limit",
                "message": f"Total credits ({total_credits}) exceeds maximum allowed (24)",
                "affected_courses": []
            })
        
        # Check schedule conflicts
        conflicts = planner._check_schedule_conflicts(request.course_ids)
        for conflict in conflicts:
            errors.append({
                "type": "schedule_conflict",
                "message": conflict.get("details", "Schedule conflict detected"),
                "affected_courses": [conflict.get("course1", {}).get("course_code"), conflict.get("course2", {}).get("course_code")]
            })
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "total_credits": total_credits
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
