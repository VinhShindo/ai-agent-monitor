from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.services.degree_audit_service import DegreeAuditService

router = APIRouter(prefix="/api/degree-audit", tags=["degree-audit"])


@router.get("/{student_id}/requirements")
async def get_graduation_requirements(
    student_id: int,
    db: Session = Depends(get_db)
):
    """Get graduation requirements for student"""
    try:
        service = DegreeAuditService(db)
        requirements = service.get_graduation_requirements(student_id)
        if "error" in requirements:
            raise HTTPException(status_code=404, detail=requirements["error"])
        return requirements
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{student_id}/transcript-mapping")
async def get_transcript_mapping(
    student_id: int,
    db: Session = Depends(get_db)
):
    """Map student transcript to CTĐT requirements"""
    try:
        service = DegreeAuditService(db)
        mapping = service.map_transcript_to_requirements(student_id)
        if "error" in mapping:
            raise HTTPException(status_code=404, detail=mapping["error"])
        return mapping
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{student_id}/gap-analysis")
async def get_gap_analysis(
    student_id: int,
    db: Session = Depends(get_db)
):
    """Get gap analysis - missing courses and credits"""
    try:
        service = DegreeAuditService(db)
        gap_analysis = service.generate_gap_analysis(student_id)
        if "error" in gap_analysis:
            raise HTTPException(status_code=404, detail=gap_analysis["error"])
        return gap_analysis
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{student_id}/eligible-courses")
async def get_eligible_courses(
    student_id: int,
    term_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get courses eligible for registration"""
    try:
        service = DegreeAuditService(db)
        eligible_courses = service.get_courses_eligible_for_registration(student_id, term_id)
        return eligible_courses
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{student_id}/check-prerequisites/{course_id}")
async def check_prerequisites(
    student_id: int,
    course_id: int,
    db: Session = Depends(get_db)
):
    """Check prerequisites for a specific course"""
    try:
        service = DegreeAuditService(db)
        prerequisites = service.check_prerequisites(student_id, course_id)
        return prerequisites
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{student_id}/progress")
async def get_progress_summary(
    student_id: int,
    db: Session = Depends(get_db)
):
    """Get degree progress summary for student"""
    try:
        service = DegreeAuditService(db)

        # Get the full mapping which contains the real credit count
        mapping = service.map_transcript_to_requirements(student_id)
        if "error" in mapping:
             raise HTTPException(status_code=404, detail=mapping["error"])

        total_earned = mapping.get("total_credits_completed", 0)
        total_required = mapping.get("total_credits_required", 0)
        gpa = mapping.get("gpa_4", 0.0)

        gap = service.generate_gap_analysis(student_id)
        graduation_eligible = gap.get("graduation_eligible", False)

        completion_pct = 0.0
        if total_required and total_required > 0:
            completion_pct = round(min(total_earned / total_required * 100, 100.0), 1)

        # Estimate graduation term based on remaining credits
        estimated_term: Optional[str] = None
        missing_credits = max(0, total_required - total_earned)
        if missing_credits > 0:
            # Assume 15–20 credits/semester
            semesters_needed = -(-missing_credits // 18)  # ceiling div
            from datetime import date
            current_year = date.today().year
            current_month = date.today().month
            current_sem = 1 if current_month <= 7 else 2
            target_sem = current_sem + semesters_needed
            extra_years = (target_sem - 1) // 2
            final_sem = ((target_sem - 1) % 2) + 1
            estimated_term = f"HK{final_sem} {current_year + extra_years}-{current_year + extra_years + 1}"
        elif graduation_eligible:
            estimated_term = "Đủ điều kiện tốt nghiệp"

        # Determine academic standing from GPA
        if gpa >= 3.6:
            academic_standing = "Xuất sắc"
        elif gpa >= 3.2:
            academic_standing = "Giỏi"
        elif gpa >= 2.5:
            academic_standing = "Khá"
        elif gpa >= 2.0:
            academic_standing = "Trung bình"
        elif gpa >= 1.0:
            academic_standing = "Yếu"
        else:
            academic_standing = "Kém"

        return {
            "total_credits_earned": total_earned,
            "total_credits_required": total_required,
            "completion_percentage": completion_pct,
            "gpa": gpa,
            "academic_standing": academic_standing,
            "estimated_graduation_term": estimated_term,
        }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
