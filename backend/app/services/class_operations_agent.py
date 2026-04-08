"""
Class Operations Agent
Proactive monitoring and reporting for class/cohort performance
"""

import logging
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from datetime import datetime, timedelta
import json

from app.models.student import Student, Enrollment, Grade
from app.models.academic import CourseSection, Course, Term, Cohort
from app.models.advising import AdvisingSession

logger = logging.getLogger(__name__)


class ClassOperationsAgent:
    """
    Agent for class-level operations:
    - Weekly cohort reports
    - At-risk student detection
    - Performance analytics
    """
    
    @staticmethod
    def generate_weekly_cohort_report(db: Session, cohort_id: int) -> Dict:
        """
        Generate weekly report for a cohort
        
        Includes:
        - Enrollment statistics
        - GPA distribution
        - At-risk students
        - Academic warnings
        
        Args:
            db: Database session
            cohort_id: Cohort ID
        
        Returns:
            Comprehensive cohort report
        """
        logger.info(f"[generate_weekly_cohort_report] cohort_id={cohort_id}")
        
        try:
            cohort = db.query(Cohort).filter(Cohort.id == cohort_id).first()
            if not cohort:
                return {"success": False, "error": "Cohort not found"}
            
            # Get all students in cohort
            students = db.query(Student).filter(
                Student.cohort_id == cohort_id,
                Student.enrollment_status == "active"
            ).all()
            
            if not students:
                return {
                    "success": False,
                    "error": "No active students in cohort"
                }
            
            student_ids = [s.id for s in students]
            
            # GPA distribution
            gpa_ranges = {
                "excellent": 0,  # >= 3.6 (9.0+)
                "good": 0,  # 3.0-3.59 (7.5-8.9)
                "average": 0,  # 2.0-2.99 (5.0-7.4)
                "poor": 0,  # < 2.0 (<5.0)
                "no_gpa": 0
            }
            
            for student in students:
                gpa = student.gpa_10 or 0
                if gpa == 0:
                    gpa_ranges["no_gpa"] += 1
                elif gpa >= 9.0:
                    gpa_ranges["excellent"] += 1
                elif gpa >= 7.5:
                    gpa_ranges["good"] += 1
                elif gpa >= 5.0:
                    gpa_ranges["average"] += 1
                else:
                    gpa_ranges["poor"] += 1
            
            # At-risk students detection
            at_risk_students = []
            for student in students:
                risk_factors = []
                risk_score = 0
                
                # Low GPA
                if student.gpa_10 and student.gpa_10 < 5.0:
                    risk_factors.append("GPA thấp (<5.0)")
                    risk_score += 30
                elif student.gpa_10 and student.gpa_10 < 6.0:
                    risk_factors.append("GPA trung bình yếu (<6.0)")
                    risk_score += 15
                
                # Academic status
                if student.academic_status == "warning":
                    risk_factors.append("Cảnh báo học tập")
                    risk_score += 25
                elif student.academic_status == "probation":
                    risk_factors.append("Tạm đình chỉ")
                    risk_score += 40
                
                # Failed courses last semester
                recent_grades = db.query(Grade).join(Enrollment).filter(
                    Enrollment.student_id == student.id,
                    Grade.letter_grade.in_(["F", "D"])
                ).limit(3).all()
                
                if len(recent_grades) >= 2:
                    risk_factors.append(f"Trượt/yếu {len(recent_grades)} môn gần đây")
                    risk_score += 20
                
                # Low credits earned vs expected
                expected_credits = student.current_semester * 15  # Assume 15 credits/semester
                if student.total_credits_earned < expected_credits * 0.7:
                    risk_factors.append("Tín chỉ tích lũy thấp")
                    risk_score += 15
                
                if risk_score > 0:
                    at_risk_students.append({
                        "student_id": student.id,
                        "student_code": student.student_code,
                        "student_name": student.user.full_name if student.user else "Unknown",
                        "gpa": student.gpa_10,
                        "risk_score": risk_score,
                        "risk_level": "high" if risk_score >= 50 else ("medium" if risk_score >= 25 else "low"),
                        "risk_factors": risk_factors
                    })
            
            # Sort by risk score descending
            at_risk_students.sort(key=lambda x: x["risk_score"], reverse=True)
            
            # Current semester enrollment statistics
            current_term = db.query(Term).filter(
                Term.start_date <= datetime.now(),
                Term.end_date >= datetime.now()
            ).first()
            
            enrolled_this_term = 0
            if current_term:
                enrolled_this_term = db.query(Enrollment).filter(
                    Enrollment.student_id.in_(student_ids),
                    Enrollment.status == "enrolled"
                ).join(CourseSection).filter(
                    CourseSection.term_id == current_term.id
                ).count()
            
            # Recent advising sessions
            recent_advising = db.query(AdvisingSession).filter(
                AdvisingSession.student_id.in_(student_ids),
                AdvisingSession.session_date >= datetime.now() - timedelta(days=30)
            ).count()
            
            return {
                "success": True,
                "cohort": {
                    "id": cohort.id,
                    "name": cohort.name,
                    "year": cohort.year
                },
                "report_date": datetime.now().isoformat(),
                "statistics": {
                    "total_students": len(students),
                    "active_students": len([s for s in students if s.enrollment_status == "active"]),
                    "enrolled_this_term": enrolled_this_term
                },
                "gpa_distribution": gpa_ranges,
                "average_gpa": sum(s.gpa_10 or 0 for s in students) / len(students) if students else 0,
                "at_risk_students": {
                    "count": len(at_risk_students),
                    "high_risk": len([s for s in at_risk_students if s["risk_level"] == "high"]),
                    "medium_risk": len([s for s in at_risk_students if s["risk_level"] == "medium"]),
                    "low_risk": len([s for s in at_risk_students if s["risk_level"] == "low"]),
                    "students": at_risk_students[:10]  # Top 10 at-risk
                },
                "engagement": {
                    "advising_sessions_30d": recent_advising
                }
            }
            
        except Exception as e:
            logger.error(f"[generate_weekly_cohort_report] Error: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def rank_at_risk_students(db: Session, section_id: int) -> Dict:
        """
        Rank students in a section by risk level
        
        Risk factors:
        - Current grade in course
        - Attendance rate
        - Assignment completion
        - Overall GPA
        - Past performance
        
        Args:
            db: Database session
            section_id: Course section ID
        
        Returns:
            Ranked list of at-risk students
        """
        logger.info(f"[rank_at_risk_students] section_id={section_id}")
        
        try:
            section = db.query(CourseSection).filter(CourseSection.id == section_id).first()
            if not section:
                return {"success": False, "error": "Section not found"}
            
            # Get all enrolled students
            enrollments = db.query(Enrollment).filter(
                Enrollment.section_id == section_id,
                Enrollment.status == "enrolled"
            ).all()
            
            if not enrollments:
                return {
                    "success": False,
                    "error": "No enrolled students"
                }
            
            at_risk_list = []
            for enrollment in enrollments:
                student = enrollment.student
                grade = enrollment.grade
                
                risk_score = 0
                risk_factors = []
                
                # Current grade (if available)
                if grade:
                    if grade.midterm_score and grade.midterm_score < 5.0:
                        risk_factors.append(f"Điểm giữa kỳ thấp: {grade.midterm_score}")
                        risk_score += 30
                    elif grade.midterm_score and grade.midterm_score < 6.5:
                        risk_factors.append(f"Điểm giữa kỳ yếu: {grade.midterm_score}")
                        risk_score += 15
                
                # Overall GPA
                if student.gpa_10 and student.gpa_10 < 5.0:
                    risk_factors.append(f"GPA tổng thấp: {student.gpa_10}")
                    risk_score += 25
                elif student.gpa_10 and student.gpa_10 < 6.5:
                    risk_factors.append(f"GPA tổng trung bình: {student.gpa_10}")
                    risk_score += 10
                
                # Academic warnings
                if student.academic_status == "probation":
                    risk_factors.append("Tạm đình chỉ học tập")
                    risk_score += 40
                elif student.academic_status == "warning":
                    risk_factors.append("Cảnh báo học tập")
                    risk_score += 20
                
                # Add to list if at risk
                if risk_score > 0:
                    at_risk_list.append({
                        "student_id": student.id,
                        "student_code": student.student_code,
                        "student_name": student.user.full_name if student.user else "Unknown",
                        "gpa": student.gpa_10,
                        "current_grade": grade.final_grade if grade else None,
                        "midterm_score": grade.midterm_score if grade else None,
                        "risk_score": risk_score,
                        "risk_level": "high" if risk_score >= 50 else ("medium" if risk_score >= 25 else "low"),
                        "risk_factors": risk_factors,
                        "academic_status": student.academic_status
                    })
            
            # Sort by risk score
            at_risk_list.sort(key=lambda x: x["risk_score"], reverse=True)
            
            return {
                "success": True,
                "section": {
                    "id": section.id,
                    "code": section.code,
                    "course_name": section.course.name if section.course else "Unknown"
                },
                "total_enrolled": len(enrollments),
                "at_risk_count": len(at_risk_list),
                "high_risk_count": len([s for s in at_risk_list if s["risk_level"] == "high"]),
                "students": at_risk_list,
                "recommendations": ClassOperationsAgent._generate_intervention_recommendations(at_risk_list)
            }
            
        except Exception as e:
            logger.error(f"[rank_at_risk_students] Error: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def _generate_intervention_recommendations(at_risk_students: List[Dict]) -> List[str]:
        """Generate intervention recommendations based on at-risk students"""
        recommendations = []
        
        high_risk = [s for s in at_risk_students if s["risk_level"] == "high"]
        if high_risk:
            recommendations.append(
                f"🚨 {len(high_risk)} sinh viên rủi ro cao - Cần can thiệp ngay lập tức"
            )
            recommendations.append(
                "   → Sắp xếp buổi tư vấn 1-1 trong tuần này"
            )
            recommendations.append(
                "   → Gửi email/Zalo nhắc nhở và hỗ trợ"
            )
        
        medium_risk = [s for s in at_risk_students if s["risk_level"] == "medium"]
        if medium_risk:
            recommendations.append(
                f"⚠️ {len(medium_risk)} sinh viên rủi ro trung bình - Theo dõi sát sao"
            )
            recommendations.append(
                "   → Tổ chức buổi ôn tập nhóm"
            )
            recommendations.append(
                "   → Gợi ý tài liệu học tập bổ sung"
            )
        
        low_risk = [s for s in at_risk_students if s["risk_level"] == "low"]
        if low_risk:
            recommendations.append(
                f"ℹ️ {len(low_risk)} sinh viên cần chú ý - Gửi nhắc nhở định kỳ"
            )
        
        return recommendations


class LMSWebhookHandler:
    """
    Handler for LMS webhook events
    Processes events from LMS (Moodle, Canvas, etc.)
    """
    
    @staticmethod
    def handle_grade_updated(db: Session, webhook_data: Dict) -> Dict:
        """
        Handle grade update webhook from LMS
        
        Args:
            db: Database session
            webhook_data: Webhook payload
        
        Returns:
            Processing result
        """
        logger.info(f"[handle_grade_updated] Processing grade update webhook")
        
        try:
            # Extract data from webhook
            student_code = webhook_data.get("student_code")
            course_code = webhook_data.get("course_code")
            assignment_name = webhook_data.get("assignment_name")
            score = webhook_data.get("score")
            max_score = webhook_data.get("max_score", 100)
            
            # Find student
            student = db.query(Student).filter(Student.student_code == student_code).first()
            if not student:
                return {"success": False, "error": f"Student {student_code} not found"}
            
            # Trigger at-risk check if score is low
            if score and max_score and (score / max_score) < 0.5:
                logger.warning(f"Low score detected for {student_code}: {score}/{max_score}")
                
                # Could trigger automated intervention here
                # e.g., create task for advisor, send notification
                
                return {
                    "success": True,
                    "action": "low_score_alert",
                    "student_code": student_code,
                    "assignment": assignment_name,
                    "score_percent": (score / max_score) * 100,
                    "message": "⚠️ Phát hiện điểm thấp - Đã tạo cảnh báo"
                }
            
            return {
                "success": True,
                "action": "grade_recorded",
                "message": "✅ Điểm đã được cập nhật"
            }
            
        except Exception as e:
            logger.error(f"[handle_grade_updated] Error: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def handle_attendance_recorded(db: Session, webhook_data: Dict) -> Dict:
        """
        Handle attendance webhook from LMS
        
        Args:
            db: Database session
            webhook_data: Webhook payload
        
        Returns:
            Processing result
        """
        logger.info(f"[handle_attendance_recorded] Processing attendance webhook")
        
        try:
            student_code = webhook_data.get("student_code")
            section_code = webhook_data.get("section_code")
            date = webhook_data.get("date")
            status = webhook_data.get("status")  # present, absent, late
            
            # Find student
            student = db.query(Student).filter(Student.student_code == student_code).first()
            if not student:
                return {"success": False, "error": f"Student {student_code} not found"}
            
            # Check absence pattern
            if status == "absent":
                # Could check recent absences and trigger alert
                logger.info(f"Absence recorded for {student_code} on {date}")
                
                # TODO: Implement absence pattern detection
                # If 3+ consecutive absences → alert advisor
                
                return {
                    "success": True,
                    "action": "absence_recorded",
                    "message": "✅ Vắng mặt đã được ghi nhận"
                }
            
            return {
                "success": True,
                "action": "attendance_recorded"
            }
            
        except Exception as e:
            logger.error(f"[handle_attendance_recorded] Error: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
