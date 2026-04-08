"""
Registration Planner Service
Sinh phương án đăng ký học phần tối ưu cho sinh viên (A/B/C options)
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime, time
from collections import defaultdict

from app.models.student import Student
from app.models.academic import Course, CourseSection, Term
from app.services.degree_audit_service import DegreeAuditService

logger = logging.getLogger(__name__)


class RegistrationPlanner:
    """
    Service tạo phương án đăng ký học phần tối ưu
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.degree_audit = DegreeAuditService(db)
    
    def generate_registration_options(
        self,
        student_id: int,
        term_id: int,
        min_credits: int = 12,
        max_credits: int = 22,
        num_options: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Sinh 2-3 phương án đăng ký học phần khác nhau
        
        Args:
            student_id: ID sinh viên
            term_id: ID học kỳ
            min_credits: Số tín chỉ tối thiểu
            max_credits: Số tín chỉ tối đa
            num_options: Số phương án cần sinh
            
        Returns:
            List of registration options with pros/cons
        """
        student = self.db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return []
        
        # Get eligible courses
        eligible_courses = self.degree_audit.get_courses_eligible_for_registration(student_id)
        
        # Filter only courses that can be registered (prerequisites met)
        can_register = [c for c in eligible_courses if c["can_register"]]
        
        if not can_register:
            return [{
                "option_name": "Không có môn khả dụng",
                "reason": "Sinh viên chưa đủ điều kiện đăng ký môn nào",
                "courses": [],
                "total_credits": 0
            }]
        
        # Get available sections for this term
        available_sections = self._get_available_sections(term_id, [c["course_id"] for c in can_register])
        
        # Check if no sections available
        if not available_sections or all(len(sections) == 0 for sections in available_sections.values()):
            return [{
                "option_name": "Không có lớp học phần",
                "reason": f"Học kỳ này chưa mở lớp cho các môn sinh viên có thể đăng ký. Có {len(can_register)} môn đủ điều kiện nhưng chưa có lớp học phần.",
                "courses": [],
                "total_credits": 0
            }]
        
        # Generate options
        options = []
        
        # Option A: Balanced - Ưu tiên cân bằng giữa bắt buộc và tự chọn
        option_a = self._generate_balanced_option(
            can_register, available_sections, min_credits, max_credits
        )
        if option_a:
            options.append({
                **option_a,
                "option_name": "A - Cân bằng",
                "strategy": "balanced",
                "description": "Kết hợp môn bắt buộc và tự chọn, phân bổ đều khối lượng"
            })
        
        # Option B: Priority Required - Ưu tiên môn bắt buộc
        option_b = self._generate_priority_required_option(
            can_register, available_sections, min_credits, max_credits
        )
        if option_b:
            options.append({
                **option_b,
                "option_name": "B - Ưu tiên bắt buộc",
                "strategy": "priority_required",
                "description": "Tập trung hoàn thành các môn bắt buộc sớm"
            })
        
        # Option C: Light Load - Tải nhẹ, ưu tiên môn dễ
        option_c = self._generate_light_load_option(
            can_register, available_sections, min_credits, max_credits
        )
        if option_c:
            options.append({
                **option_c,
                "option_name": "C - Tải nhẹ",
                "strategy": "light_load",
                "description": "Giảm áp lực học tập, ưu tiên môn dễ và ít tín"
            })
        
        # Add analysis for each option
        for option in options:
            option["analysis"] = self._analyze_option(student, option)
            option["schedule"] = self._optimize_schedule(option["courses"])
            option["risks"] = self._assess_risks(student, option)
            option["recommendation_score"] = self._calculate_recommendation_score(student, option)
        
        # Sort by recommendation score
        options.sort(key=lambda x: x["recommendation_score"], reverse=True)
        
        return options[:num_options]
    
    def _get_available_sections(self, term_id: int, course_ids: List[int]) -> Dict[int, List[Dict]]:
        """
        Lấy các lớp học phần còn chỗ cho term
        
        Returns:
            Dict mapping course_id -> list of available sections
        """
        sections_query = self.db.query(CourseSection).filter(
            and_(
                CourseSection.term_id == term_id,
                CourseSection.course_id.in_(course_ids),
                CourseSection.current_students < CourseSection.max_students
            )
        ).all()
        
        sections_by_course = defaultdict(list)
        
        for section in sections_query:
            sections_by_course[section.course_id].append({
                "section_id": section.id,
                "section_code": section.code,
                "lecturer_id": section.lecturer_id,
                "schedule": None,  # TODO: format schedule from day_of_week, start_period, end_period
                "room": section.room,
                "available_slots": section.max_students - section.current_students,
                "current_students": section.current_students,
                "max_students": section.max_students
            })
        
        return dict(sections_by_course)
    
    def _generate_balanced_option(
        self,
        eligible_courses: List[Dict],
        available_sections: Dict,
        min_credits: int,
        max_credits: int
    ) -> Optional[Dict]:
        """Generate balanced option"""
        selected = []
        total_credits = 0
        
        # Prioritize required courses in early semesters
        required = [c for c in eligible_courses if c["is_required"]]
        required.sort(key=lambda x: x["semester_recommended"] or 99)
        
        # Add required courses first (up to 60% of max_credits)
        target_required_credits = int(max_credits * 0.6)
        for course in required:
            if course["course_id"] not in available_sections:
                continue
            
            if total_credits + course["credits"] <= target_required_credits:
                selected.append(course)
                total_credits += course["credits"]
        
        # Fill remaining with electives
        electives = [c for c in eligible_courses if not c["is_required"]]
        electives.sort(key=lambda x: x["semester_recommended"] or 99)
        
        for course in electives:
            if course["course_id"] not in available_sections:
                continue
            
            if total_credits + course["credits"] <= max_credits:
                selected.append(course)
                total_credits += course["credits"]
            
            if total_credits >= min_credits:
                break
        
        if total_credits < min_credits:
            return None
        
        return {
            "courses": selected,
            "total_credits": total_credits,
            "required_count": len([c for c in selected if c["is_required"]]),
            "elective_count": len([c for c in selected if not c["is_required"]])
        }
    
    def _generate_priority_required_option(
        self,
        eligible_courses: List[Dict],
        available_sections: Dict,
        min_credits: int,
        max_credits: int
    ) -> Optional[Dict]:
        """Generate option focusing on required courses"""
        selected = []
        total_credits = 0
        
        # Sort required courses by semester
        required = [c for c in eligible_courses if c["is_required"]]
        required.sort(key=lambda x: x["semester_recommended"] or 99)
        
        # Add all possible required courses
        for course in required:
            if course["course_id"] not in available_sections:
                continue
            
            if total_credits + course["credits"] <= max_credits:
                selected.append(course)
                total_credits += course["credits"]
        
        # Fill to min_credits with electives if needed
        if total_credits < min_credits:
            electives = [c for c in eligible_courses if not c["is_required"]]
            for course in electives:
                if course["course_id"] not in available_sections:
                    continue
                
                if total_credits + course["credits"] <= max_credits:
                    selected.append(course)
                    total_credits += course["credits"]
                
                if total_credits >= min_credits:
                    break
        
        if total_credits < min_credits:
            return None
        
        return {
            "courses": selected,
            "total_credits": total_credits,
            "required_count": len([c for c in selected if c["is_required"]]),
            "elective_count": len([c for c in selected if not c["is_required"]])
        }
    
    def _generate_light_load_option(
        self,
        eligible_courses: List[Dict],
        available_sections: Dict,
        min_credits: int,
        max_credits: int
    ) -> Optional[Dict]:
        """Generate lighter load option"""
        selected = []
        total_credits = 0
        
        # Target lower end of credit range
        target_credits = min_credits + 3  # Slightly above minimum
        
        # Prioritize courses with fewer credits
        all_courses = sorted(eligible_courses, key=lambda x: x["credits"])
        
        for course in all_courses:
            if course["course_id"] not in available_sections:
                continue
            
            if total_credits + course["credits"] <= target_credits:
                selected.append(course)
                total_credits += course["credits"]
            
            if total_credits >= min_credits:
                break
        
        if total_credits < min_credits:
            return None
        
        return {
            "courses": selected,
            "total_credits": total_credits,
            "required_count": len([c for c in selected if c["is_required"]]),
            "elective_count": len([c for c in selected if not c["is_required"]])
        }
    
    def _optimize_schedule(self, courses: List[Dict]) -> Dict[str, Any]:
        """
        Tối ưu thời khóa biểu (simplified version)
        
        TODO: Implement full constraint solver
        """
        # Placeholder for schedule optimization
        return {
            "status": "optimized",
            "conflicts": [],
            "distribution": "balanced",
            "note": "Schedule optimization pending full implementation"
        }
    
    def _analyze_option(self, student: Student, option: Dict) -> Dict[str, Any]:
        """Analyze pros and cons of an option"""
        analysis = {
            "pros": [],
            "cons": [],
            "notes": []
        }
        
        total_credits = option["total_credits"]
        required_count = option["required_count"]
        
        # Pros
        if required_count >= 3:
            analysis["pros"].append(f"Hoàn thành {required_count} môn bắt buộc")
        
        if 15 <= total_credits <= 18:
            analysis["pros"].append("Khối lượng học tập vừa phải, cân bằng")
        
        # Cons
        if total_credits > 20:
            analysis["cons"].append("Khối lượng học tập nặng, cần cân nhắc")
        
        if total_credits < 15:
            analysis["cons"].append("Khối lượng học tập nhẹ, tiến độ chậm")
        
        if required_count == 0:
            analysis["cons"].append("Không có môn bắt buộc, không tiến triển CTĐT")
        
        return analysis
    
    def _assess_risks(self, student: Student, option: Dict) -> List[Dict]:
        """Assess risks for this option"""
        risks = []
        
        total_credits = option["total_credits"]
        
        # Check student's current GPA
        if student.gpa_4 and student.gpa_4 < 2.5:
            if total_credits > 18:
                risks.append({
                    "type": "overload_risk",
                    "severity": "high",
                    "message": "GPA thấp, tải học nặng có thể gây rủi ro"
                })
        
        # Check for difficult courses (placeholder)
        # TODO: Add course difficulty assessment
        
        return risks
    
    def _calculate_recommendation_score(self, student: Student, option: Dict) -> float:
        """
        Calculate recommendation score (0-100)
        Higher is better
        """
        score = 50.0  # Base score
        
        # Credit load scoring
        total_credits = option["total_credits"]
        if 15 <= total_credits <= 18:
            score += 20
        elif 12 <= total_credits <= 21:
            score += 10
        
        # Required courses scoring
        required_count = option["required_count"]
        score += min(required_count * 5, 20)
        
        # Risk penalty
        risks = option.get("risks", [])
        high_risk_count = len([r for r in risks if r["severity"] == "high"])
        score -= high_risk_count * 10
        
        # GPA consideration
        if student.gpa_4:
            if student.gpa_4 >= 3.0:
                score += 10  # Can handle more
            elif student.gpa_4 < 2.0:
                score -= 10  # Need lighter load
        
        return max(0, min(100, score))
    
    def create_registration_draft(
        self,
        student_id: int,
        term_id: int,
        selected_courses: List[int],
        notes: str = None
    ) -> Dict[str, Any]:
        """
        Tạo draft đăng ký cho sinh viên
        
        Args:
            student_id: ID sinh viên
            term_id: ID học kỳ
            selected_courses: Danh sách course_id được chọn
            notes: Ghi chú
            
        Returns:
            Draft registration details
        """
        # Validate courses
        courses = self.db.query(Course).filter(Course.id.in_(selected_courses)).all()
        
        total_credits = sum(c.credits for c in courses)
        
        draft = {
            "student_id": student_id,
            "term_id": term_id,
            "courses": [
                {
                    "course_id": c.id,
                    "course_code": c.course_code,
                    "course_name": c.course_name,
                    "credits": c.credits
                }
                for c in courses
            ],
            "total_credits": total_credits,
            "status": "draft",
            "created_at": datetime.utcnow().isoformat(),
            "notes": notes,
            "requires_advisor_approval": True  # Always require approval
        }
        
        # Validate against constraints
        validation = self._validate_draft(student_id, draft)
        draft["validation"] = validation
        
        return draft
    
    def _validate_draft(self, student_id: int, draft: Dict) -> Dict[str, Any]:
        """Validate registration draft"""
        validation = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check credit limits (12-22)
        total_credits = draft["total_credits"]
        if total_credits < 12:
            validation["errors"].append("Số tín chỉ thấp hơn tối thiểu (12)")
            validation["is_valid"] = False
        elif total_credits > 22:
            validation["errors"].append("Số tín chỉ vượt giới hạn (22)")
            validation["is_valid"] = False
        
        # Check prerequisites
        eligible = self.degree_audit.get_courses_eligible_for_registration(student_id)
        eligible_ids = {c["course_id"] for c in eligible if c["can_register"]}
        
        for course in draft["courses"]:
            if course["course_id"] not in eligible_ids:
                validation["errors"].append(
                    f"Môn {course['course_code']} chưa đủ điều kiện đăng ký"
                )
                validation["is_valid"] = False
        
        # Check schedule conflicts (placeholder)
        # TODO: Implement schedule conflict detection
        
        return validation
