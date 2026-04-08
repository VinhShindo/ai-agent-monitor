"""
Analytics router — statistics for Lecturer, Advisor, Staff.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from typing import Optional

from app.database import get_db
from app.services.auth import get_lecturer_user, get_advisor_user, get_staff_user
from app.models.user import User
from app.models.lecturer import Lecturer
from app.models.student import Student, Enrollment, Grade, Attendance
from app.models.academic import ClassAdmin, CourseSection, Course, Term, Major, Cohort
from app.models.finance import StudentFinanceSummary

router = APIRouter(prefix="/analytics", tags=["analytics"])


# ──────────────────────────────────────────────────────────
# LECTURER ANALYTICS
# ──────────────────────────────────────────────────────────

@router.get("/lecturer")
def lecturer_statistics(
    term_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_lecturer_user),
):
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Lecturer profile not found")

    # Query sections taught by this lecturer
    sections_q = db.query(CourseSection).filter(CourseSection.lecturer_id == lecturer.id)
    if term_id:
        sections_q = sections_q.filter(CourseSection.term_id == term_id)
    sections = sections_q.all()
    section_ids = [s.id for s in sections]

    if not section_ids:
        return {
            "lecturer_id": lecturer.id,
            "total_sections": 0,
            "total_students": 0,
            "overall_pass_rate": None,
            "overall_attendance_rate": None,
            "sections": [],
            "terms_available": _get_lecturer_terms(lecturer.id, db),
            "selected_term_id": term_id,
        }

    course_ids = list({s.course_id for s in sections if s.course_id})
    term_ids = list({s.term_id for s in sections if s.term_id})

    course_rows = db.query(Course).filter(Course.id.in_(course_ids)).all() if course_ids else []
    term_rows = db.query(Term).filter(Term.id.in_(term_ids)).all() if term_ids else []
    course_map = {c.id: c for c in course_rows}
    term_map = {t.id: t for t in term_rows}

    enrollment_counts = {
        sid: cnt
        for sid, cnt in (
            db.query(Enrollment.section_id, func.count(Enrollment.id))
            .filter(
                Enrollment.section_id.in_(section_ids),
                Enrollment.status.in_(["enrolled", "completed"])
            )
            .group_by(Enrollment.section_id)
            .all()
        )
    }

    grade_rows = (
        db.query(Enrollment.section_id, Grade.letter_grade, Grade.is_passed)
        .join(Enrollment, Enrollment.id == Grade.enrollment_id)
        .filter(Enrollment.section_id.in_(section_ids))
        .all()
    )

    attendance_rows = (
        db.query(
            Attendance.section_id,
            func.count(Attendance.id),
            func.sum(case((Attendance.status.in_(["present", "late"]), 1), else_=0))
        )
        .filter(Attendance.section_id.in_(section_ids))
        .group_by(Attendance.section_id)
        .all()
    )
    attendance_map = {
        sid: {"total": int(total or 0), "present": int(present or 0)}
        for sid, total, present in attendance_rows
    }

    grade_dist_template = {"A+": 0, "A": 0, "B+": 0, "B": 0, "C+": 0, "C": 0, "D+": 0, "D": 0, "F": 0, "Chưa có": 0}
    grade_stats_map = {
        sid: {
            "dist": grade_dist_template.copy(),
            "passed": 0,
            "total": 0,
        }
        for sid in section_ids
    }

    for sec_id, letter_grade, is_passed in grade_rows:
        sec_stats = grade_stats_map[sec_id]
        if letter_grade and letter_grade in sec_stats["dist"]:
            sec_stats["dist"][letter_grade] += 1
        else:
            sec_stats["dist"]["Chưa có"] += 1
        sec_stats["total"] += 1
        if is_passed:
            sec_stats["passed"] += 1

    section_data = []
    total_students_all = 0
    pass_sum = 0
    pass_total = 0
    present_sum = 0
    present_total = 0

    for sec in sections:
        course = course_map.get(sec.course_id)
        term = term_map.get(sec.term_id)

        student_count = int(enrollment_counts.get(sec.id, 0))
        total_students_all += student_count

        sec_grades = grade_stats_map.get(sec.id, {"dist": grade_dist_template.copy(), "passed": 0, "total": 0})
        grade_dist = sec_grades["dist"]
        passed = int(sec_grades["passed"])
        grades_total = int(sec_grades["total"])
        pass_rate = round(passed / grades_total * 100, 1) if grades_total else None
        pass_sum += passed
        pass_total += grades_total

        sec_attendance = attendance_map.get(sec.id, {"total": 0, "present": 0})
        present_count = int(sec_attendance["present"])
        attendance_total = int(sec_attendance["total"])
        att_rate = round(present_count / attendance_total * 100, 1) if attendance_total else None
        present_sum += present_count
        present_total += attendance_total

        section_data.append({
            "section_id": sec.id,
            "section_code": sec.code,
            "course_id": sec.course_id,
            "course_name": course.name if course else "?",
            "course_code": course.code if course else "?",
            "term_name": term.name if term else "?",
            "term_id": sec.term_id,
            "student_count": student_count,
            "max_students": sec.max_students,
            "fill_rate": round(student_count / sec.max_students * 100, 1) if sec.max_students else 0,
            "grade_distribution": grade_dist,
            "pass_rate": pass_rate,
            "attendance_rate": att_rate,
        })

    # Overall metrics
    overall_pass_rate = round(pass_sum / pass_total * 100, 1) if pass_total > 0 else None
    overall_att_rate = round(present_sum / present_total * 100, 1) if present_total > 0 else None

    # Terms taught
    term_ids_taught = list({s.term_id for s in sections})

    return {
        "lecturer_id": lecturer.id,
        "total_sections": len(sections),
        "total_students": total_students_all,
        "overall_pass_rate": overall_pass_rate,
        "overall_attendance_rate": overall_att_rate,
        "sections": section_data,
        "terms_available": _get_lecturer_terms(lecturer.id, db),
        "selected_term_id": term_id,
    }


def _get_lecturer_terms(lecturer_id: int, db: Session):
    rows = (
        db.query(Term)
        .join(CourseSection, CourseSection.term_id == Term.id)
        .filter(CourseSection.lecturer_id == lecturer_id)
        .distinct()
        .order_by(Term.id.desc())
        .all()
    )
    return [{"id": t.id, "name": t.name} for t in rows]


# ──────────────────────────────────────────────────────────
# ADVISOR ANALYTICS
# ──────────────────────────────────────────────────────────

@router.get("/advisor")
def advisor_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_advisor_user),
):
    lecturer = db.query(Lecturer).filter(Lecturer.user_id == current_user.id).first()
    if not lecturer:
        raise HTTPException(status_code=404, detail="Advisor profile not found")

    # Classes this advisor manages
    classes = db.query(ClassAdmin).filter(ClassAdmin.advisor_id == lecturer.id).all()
    class_ids = [c.id for c in classes]

    if not class_ids:
        return {
            "advisor_id": lecturer.id,
            "total_classes": 0,
            "total_students": 0,
            "academic_status": {"normal": 0, "warning": 0, "probation": 0, "suspended": 0},
            "avg_gpa": None,
            "gpa_risk": {"below_1": 0, "below_2": 0},
            "enrollment_status": {"active": 0, "graduated": 0, "dropped": 0},
            "classes": [],
        }

    students = db.query(Student).filter(Student.class_admin_id.in_(class_ids)).all()

    # Academic status counts
    academic_status = {"normal": 0, "warning": 0, "probation": 0, "suspended": 0}
    for s in students:
        status = s.academic_status if s.academic_status in academic_status else "normal"
        academic_status[status] += 1

    # GPA stats
    gpas = [s.gpa_10 for s in students if s.gpa_10 is not None]
    avg_gpa = round(sum(gpas) / len(gpas), 2) if gpas else None
    below_1 = sum(1 for g in gpas if g < 1.0)
    below_2 = sum(1 for g in gpas if g < 2.0)

    # Enrollment status (student-level enrollment_status field)
    enrollment_status = {"active": 0, "graduated": 0, "dropped": 0, "other": 0}
    for s in students:
        st = getattr(s, "enrollment_status", None) or "active"
        if st in enrollment_status:
            enrollment_status[st] += 1
        else:
            enrollment_status["other"] += 1

    # Per-class breakdown
    class_data = []
    for cls in classes:
        cls_students = [s for s in students if s.class_admin_id == cls.id]
        cls_gpas = [s.gpa_10 for s in cls_students if s.gpa_10 is not None]
        cls_warnings = sum(1 for s in cls_students if s.academic_status in ("warning", "probation", "suspended"))
        major = db.query(Major).filter(Major.id == cls.major_id).first()
        cohort = db.query(Cohort).filter(Cohort.id == cls.cohort_id).first()
        class_data.append({
            "class_id": cls.id,
            "class_code": cls.code,
            "class_name": cls.name,
            "major_name": major.name if major else "?",
            "cohort_name": cohort.name if cohort else "?",
            "student_count": len(cls_students),
            "avg_gpa": round(sum(cls_gpas) / len(cls_gpas), 2) if cls_gpas else None,
            "warning_count": cls_warnings,
            "status_breakdown": {
                "normal": sum(1 for s in cls_students if s.academic_status == "normal"),
                "warning": sum(1 for s in cls_students if s.academic_status == "warning"),
                "probation": sum(1 for s in cls_students if s.academic_status == "probation"),
                "suspended": sum(1 for s in cls_students if s.academic_status == "suspended"),
            },
        })

    return {
        "advisor_id": lecturer.id,
        "total_classes": len(classes),
        "total_students": len(students),
        "academic_status": academic_status,
        "avg_gpa": avg_gpa,
        "gpa_risk": {"below_1": below_1, "below_2": below_2},
        "enrollment_status": enrollment_status,
        "classes": class_data,
    }


# ──────────────────────────────────────────────────────────
# STAFF ANALYTICS
# ──────────────────────────────────────────────────────────

@router.get("/staff")
def staff_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_staff_user),
):
    from app.models.lecturer import Lecturer as LecturerModel
    from app.models.academic import Course

    # Totals
    total_students = db.query(Student).count()
    total_lecturers = db.query(LecturerModel).count()
    total_courses = db.query(Course).count()
    total_sections = db.query(CourseSection).count()
    active_terms = db.query(Term).filter(Term.is_current == True).count()

    # Academic status
    academic_status_rows = (
        db.query(Student.academic_status, func.count(Student.id))
        .group_by(Student.academic_status)
        .all()
    )
    academic_status = {"normal": 0, "warning": 0, "probation": 0, "suspended": 0}
    for status, cnt in academic_status_rows:
        key = status if status in academic_status else "normal"
        academic_status[key] += cnt

    # GPA stats
    gpa_rows = db.query(Student.gpa_10).filter(Student.gpa_10.isnot(None)).all()
    gpas = [r[0] for r in gpa_rows]
    avg_gpa_all = round(sum(gpas) / len(gpas), 2) if gpas else None
    gpa_below_2 = sum(1 for g in gpas if g < 2.0)

    # By major
    major_rows = (
        db.query(Major.name, func.count(Student.id), func.avg(Student.gpa_10))
        .join(ClassAdmin, ClassAdmin.major_id == Major.id)
        .join(Student, Student.class_admin_id == ClassAdmin.id)
        .group_by(Major.id, Major.name)
        .order_by(func.count(Student.id).desc())
        .all()
    )
    by_major = [
        {
            "major_name": name,
            "student_count": cnt,
            "avg_gpa": round(avg, 2) if avg else None,
        }
        for name, cnt, avg in major_rows
    ]

    # By cohort
    cohort_rows = (
        db.query(Cohort.name, func.count(Student.id))
        .join(ClassAdmin, ClassAdmin.cohort_id == Cohort.id)
        .join(Student, Student.class_admin_id == ClassAdmin.id)
        .group_by(Cohort.id, Cohort.name)
        .order_by(Cohort.name.desc())
        .all()
    )
    by_cohort = [{"cohort_name": name, "student_count": cnt} for name, cnt in cohort_rows]

    # Section fill rate
    fill_data = db.query(
        func.sum(CourseSection.current_students),
        func.sum(CourseSection.max_students)
    ).first()
    fill_rate = None
    if fill_data and fill_data[1]:
        fill_rate = round((fill_data[0] or 0) / fill_data[1] * 100, 1)

    # Finance summary
    finance_summary = {"total_debt": None, "paid_rate": None}
    try:
        fin_rows = db.query(
            func.sum(StudentFinanceSummary.tuition_fee),
            func.sum(StudentFinanceSummary.debt_amount),
        ).first()
        if fin_rows and fin_rows[0]:
            total_fee = fin_rows[0] or 0
            total_debt = fin_rows[1] or 0
            paid = total_fee - total_debt
            finance_summary = {
                "total_fee": round(total_fee, 0),
                "total_debt": round(total_debt, 0),
                "paid_amount": round(paid, 0),
                "paid_rate": round(paid / total_fee * 100, 1) if total_fee else 0,
            }
    except Exception:
        pass

    # Grade distribution across all sections
    grade_rows = (
        db.query(Grade.letter_grade, func.count(Grade.id))
        .filter(Grade.letter_grade.isnot(None))
        .group_by(Grade.letter_grade)
        .all()
    )
    grade_distribution = {lg: cnt for lg, cnt in grade_rows}

    # Enrollment status distribution
    enroll_rows = (
        db.query(Enrollment.status, func.count(Enrollment.id))
        .group_by(Enrollment.status)
        .all()
    )
    enrollment_status = {s: c for s, c in enroll_rows}

    return {
        "totals": {
            "students": total_students,
            "lecturers": total_lecturers,
            "courses": total_courses,
            "sections": total_sections,
            "active_terms": active_terms,
        },
        "academic_status": academic_status,
        "avg_gpa": avg_gpa_all,
        "gpa_below_2": gpa_below_2,
        "section_fill_rate": fill_rate,
        "grade_distribution": grade_distribution,
        "enrollment_status": enrollment_status,
        "by_major": by_major,
        "by_cohort": by_cohort,
        "finance_summary": finance_summary,
    }
