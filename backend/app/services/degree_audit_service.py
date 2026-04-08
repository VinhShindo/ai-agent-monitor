"""
Degree Audit Service
Kiểm tra tiến độ CTĐT (Chương trình đào tạo) của sinh viên
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.models.student import Student, Grade, Enrollment
from app.models.academic import Course, Curriculum, CoursePrerequisite, CohortMajor

logger = logging.getLogger(__name__)


class DegreeAuditService:
    """
    Service kiểm tra tiến độ hoàn thành chương trình đào tạo
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_graduation_requirements(self, student_id: int) -> Dict[str, Any]:
        """
        Lấy yêu cầu tốt nghiệp cho sinh viên
        
        Args:
            student_id: ID sinh viên
            
        Returns:
            Dict chứa requirements: total_credits, groups, gpa_requirement, etc.
        """
        student = self.db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return {"error": "Student not found"}
        
        # Get curriculum from cohort/major
        cohort = student.cohort
        major = student.major
        
        if not cohort or not major:
            return {"error": "Student missing cohort or major information"}
        
        # Get cohort_major
        cohort_major = self.db.query(CohortMajor).filter(
            and_(
                CohortMajor.cohort_id == cohort.id,
                CohortMajor.major_id == major.id
            )
        ).first()
        
        if not cohort_major:
            return {"error": "Cohort major not found"}
        
        # Get curriculum requirements
        curricula = self.db.query(Curriculum).filter(
            Curriculum.cohort_major_id == cohort_major.id
        ).all()
        
        # Build requirements structure
        requirements = {
            "student_id": student_id,
            "student_code": student.student_code,
            "cohort": cohort.code,
            "major": major.name,
            "total_credits_required": cohort_major.total_credits or cohort.total_credits or 120,
            "min_gpa_4": 2.0,  # Default minimum GPA
            "groups": {}
        }
        
        # Group courses by type (required vs elective)
        required_credits = 0
        elective_credits = 0
        
        for curr in curricula:
            course = curr.course
            if not course:
                continue
            
            course_type = "required" if curr.is_required else "elective"
            
            if course_type not in requirements["groups"]:
                requirements["groups"][course_type] = {
                    "type": course_type,
                    "credits_required": 0,
                    "courses": []
                }
            
            requirements["groups"][course_type]["credits_required"] += course.credits
            requirements["groups"][course_type]["courses"].append({
                "course_id": course.id,
                "course_code": course.code,
                "course_name": course.name,
                "credits": course.credits,
                "semester": curr.semester,
                "is_required": curr.is_required
            })
        
        return requirements
    
    def map_transcript_to_requirements(self, student_id: int) -> Dict[str, Any]:
        """
        Map bảng điểm của sinh viên vào yêu cầu CTĐT
        
        Args:
            student_id: ID sinh viên
            
        Returns:
            Dict showing which requirements are satisfied and which are not
        """
        student = self.db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return {"error": "Student not found"}
        
        # Get graduation requirements
        requirements = self.get_graduation_requirements(student_id)
        if "error" in requirements:
            return requirements
        
        # Get student's completed courses (passed grades)
        completed_grades = self.db.query(Grade).filter(
            and_(
                Grade.student_id == student_id,
                or_(
                    Grade.letter_grade.in_(["A+", "A", "B+", "B", "C+", "C", "D+", "D"]),
                    Grade.total_score_10 >= 4.0  # Pass threshold
                )
            )
        ).all()
        
        # Build mapping
        completed_courses = {}
        for grade in completed_grades:
            enrollment = grade.enrollment
            if not enrollment or not enrollment.section:
                continue
            
            course = enrollment.section.course
            if not course:
                continue
            
            # Store best grade if retaken
            if course.id not in completed_courses or grade.total_score_10 > completed_courses[course.id]["score_10"]:
                completed_courses[course.id] = {
                    "course_id": course.id,
                    "course_code": course.code,
                    "course_name": course.name,
                    "credits": course.credits,
                    "grade": grade.letter_grade,
                    "score_10": grade.total_score_10,
                    "score_4": grade.total_score_4,
                    "term_id": enrollment.section.term_id if enrollment.section else None,
                    "status": "PASS",
                    "completed": True
                }
        
        # Map completed to requirements
        mapping = {
            "total_credits_completed": 0, # Will calculate below
            "total_credits_required": requirements["total_credits_required"],
            "gpa_4": student.gpa_4 or 0.0,
            "groups": {}
        }
        
        total_mapped_credits = 0
        for group_name, group_data in requirements["groups"].items():
            group_mapping = {
                "type": group_name,
                "credits_required": group_data["credits_required"],
                "credits_completed": 0,
                "courses_required": len([c for c in group_data["courses"] if c["is_required"]]),
                "courses_completed": 0,
                "completed_courses": [],
                "missing_courses": []
            }
            
            for req_course in group_data["courses"]:
                course_id = req_course["course_id"]
                
                if course_id in completed_courses:
                    # Course completed
                    group_mapping["credits_completed"] += req_course["credits"]
                    group_mapping["courses_completed"] += 1
                    group_mapping["completed_courses"].append({
                        **req_course,
                        "completed": True,
                        "status": "PASS",
                        "grade_info": completed_courses[course_id]
                    })
                    total_mapped_credits += req_course["credits"]
                elif req_course["is_required"]:
                    # Required course not completed
                    group_mapping["missing_courses"].append({
                        **req_course,
                        "completed": False,
                        "status": "MISSING"
                    })
            
            mapping["groups"][group_name] = group_mapping
        
        mapping["total_credits_completed"] = total_mapped_credits
        return mapping

    
    def generate_gap_analysis(self, student_id: int) -> Dict[str, Any]:
        """
        Phân tích khoảng cách (gap) giữa hiện tại và yêu cầu tốt nghiệp
        
        Args:
            student_id: ID sinh viên
            
        Returns:
            Dict với danh sách gaps và lý do
        """
        mapping = self.map_transcript_to_requirements(student_id)
        if "error" in mapping:
            return mapping
        
        gaps = {
            "student_id": student_id,
            "is_on_track": True,
            "can_graduate": True,
            "issues": [],
            "missing_credits": 0,
            "missing_courses": [],
            "warnings": []
        }
        
        # Check total credits
        credits_gap = mapping["total_credits_required"] - mapping["total_credits_completed"]
        if credits_gap > 0:
            gaps["missing_credits"] = credits_gap
            gaps["can_graduate"] = False
            gaps["issues"].append({
                "type": "credits_shortage",
                "severity": "critical",
                "message": f"Thiếu {credits_gap} tín chỉ để đủ yêu cầu tốt nghiệp",
                "required": mapping["total_credits_required"],
                "completed": mapping["total_credits_completed"]
            })
        
        # Check GPA
        if mapping["gpa_4"] < 2.0:
            gaps["can_graduate"] = False
            gaps["issues"].append({
                "type": "gpa_too_low",
                "severity": "critical",
                "message": f"GPA hiện tại {mapping['gpa_4']:.2f} thấp hơn yêu cầu 2.0",
                "current_gpa": mapping["gpa_4"],
                "required_gpa": 2.0
            })
        elif mapping["gpa_4"] < 2.5:
            gaps["warnings"].append({
                "type": "gpa_warning",
                "severity": "medium",
                "message": f"GPA {mapping['gpa_4']:.2f} gần ngưỡng cảnh báo, cần cải thiện",
                "current_gpa": mapping["gpa_4"]
            })
        
        # Check each group
        for group_name, group_data in mapping["groups"].items():
            credits_needed = group_data["credits_required"] - group_data["credits_completed"]
            
            if credits_needed > 0:
                gaps["is_on_track"] = False
                gaps["issues"].append({
                    "type": "group_credits_shortage",
                    "severity": "high",
                    "group": group_name,
                    "message": f"Thiếu {credits_needed} tín chỉ nhóm {group_name}",
                    "required": group_data["credits_required"],
                    "completed": group_data["credits_completed"]
                })
            
            # Check missing required courses
            if group_data["missing_courses"]:
                for missing in group_data["missing_courses"]:
                    gaps["missing_courses"].append({
                        "course_id": missing["course_id"],
                        "course_code": missing["course_code"],
                        "course_name": missing["course_name"],
                        "credits": missing["credits"],
                        "group": group_name,
                        "semester_recommended": missing["semester"]
                    })
                    
                    gaps["issues"].append({
                        "type": "missing_required_course",
                        "severity": "high",
                        "course_code": missing["course_code"],
                        "course_name": missing["course_name"],
                        "message": f"Chưa hoàn thành môn bắt buộc: {missing['course_code']} - {missing['course_name']}",
                        "group": group_name
                    })
        
        # Check prerequisites for upcoming courses
        prerequisite_warnings = self._check_prerequisites(student_id)
        if prerequisite_warnings:
            gaps["warnings"].extend(prerequisite_warnings)
        
        return gaps
    
    def _check_prerequisites(self, student_id: int) -> List[Dict]:
        """
        Kiểm tra môn tiên quyết cho các môn sinh viên có thể đăng ký
        
        Returns:
            List of prerequisite warnings
        """
        warnings = []
        
        student = self.db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return warnings
        
        # Get completed courses
        completed_course_ids = set()
        completed_grades = self.db.query(Grade).filter(
            and_(
                Grade.student_id == student_id,
                or_(
                    Grade.letter_grade.in_(["A+", "A", "B+", "B", "C+", "C", "D+", "D"]),
                    Grade.total_score_10 >= 4.0
                )
            )
        ).all()
        
        for grade in completed_grades:
            if grade.enrollment and grade.enrollment.section:
                completed_course_ids.add(grade.enrollment.section.course_id)
        
        # Get cohort_major
        cohort_major = self.db.query(CohortMajor).filter(
            and_(
                CohortMajor.cohort_id == student.cohort_id,
                CohortMajor.major_id == student.major_id
            )
        ).first()
        
        if not cohort_major:
            return warnings
        
        # Get curriculum courses not yet taken
        curricula = self.db.query(Curriculum).filter(
            Curriculum.cohort_major_id == cohort_major.id
        ).all()
        
        for curr in curricula:
            if curr.course_id in completed_course_ids:
                continue
            
            # Check prerequisites
            prerequisites = self.db.query(CoursePrerequisite).filter(
                CoursePrerequisite.course_id == curr.course_id
            ).all()
            
            for prereq in prerequisites:
                if prereq.prerequisite_id not in completed_course_ids:
                    prereq_course = self.db.query(Course).filter(
                        Course.id == prereq.prerequisite_id
                    ).first()
                    
                    course = curr.course
                    
                    if prereq_course and course:
                        warnings.append({
                            "type": "prerequisite_not_met",
                            "severity": "medium",
                            "message": f"Để đăng ký {course.code}, cần hoàn thành {prereq_course.code}",
                            "course_code": course.code,
                            "course_name": course.name,
                            "prerequisite_code": prereq_course.code,
                            "prerequisite_name": prereq_course.name
                        })
        
        return warnings
    
    def get_courses_eligible_for_registration(self, student_id: int) -> List[Dict]:
        """
        Lấy danh sách môn sinh viên có thể đăng ký (đã đủ tiên quyết)
        
        Returns:
            List of courses student can register for
        """
        student = self.db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return []
        
        # Get completed course IDs
        completed_course_ids = set()
        completed_grades = self.db.query(Grade).filter(
            and_(
                Grade.student_id == student_id,
                or_(
                    Grade.letter_grade.in_(["A+", "A", "B+", "B", "C+", "C", "D+", "D"]),
                    Grade.total_score_10 >= 4.0
                )
            )
        ).all()
        
        for grade in completed_grades:
            if grade.enrollment and grade.enrollment.section:
                completed_course_ids.add(grade.enrollment.section.course_id)
        
        # Get cohort_major
        cohort_major = self.db.query(CohortMajor).filter(
            and_(
                CohortMajor.cohort_id == student.cohort_id,
                CohortMajor.major_id == student.major_id
            )
        ).first()
        
        if not cohort_major:
            return []
        
        # Get curriculum courses not yet completed
        curricula = self.db.query(Curriculum).filter(
            Curriculum.cohort_major_id == cohort_major.id
        ).all()
        
        eligible_courses = []
        
        for curr in curricula:
            if curr.course_id in completed_course_ids:
                continue  # Already completed
            
            course = curr.course
            if not course:
                continue
            
            # Check all prerequisites
            prerequisites = self.db.query(CoursePrerequisite).filter(
                CoursePrerequisite.course_id == curr.course_id
            ).all()
            
            prerequisites_met = True
            missing_prereqs = []
            
            for prereq in prerequisites:
                if prereq.prerequisite_id not in completed_course_ids:
                    prerequisites_met = False
                    prereq_course = self.db.query(Course).filter(
                        Course.id == prereq.prerequisite_id
                    ).first()
                    if prereq_course:
                        missing_prereqs.append({
                            "code": prereq_course.code,
                            "name": prereq_course.name
                        })
            
            eligible_courses.append({
                "course_id": course.id,
                "course_code": course.code,
                "course_name": course.name,
                "credits": course.credits,
                "semester_recommended": curr.semester,
                "is_required": curr.is_required,
                "prerequisites_met": prerequisites_met,
                "missing_prerequisites": missing_prereqs,
                "can_register": prerequisites_met
            })
        
        # Sort by semester and required status
        eligible_courses.sort(
            key=lambda x: (x["semester_recommended"] or 99, not x["is_required"])
        )
        
        return eligible_courses
    
    def estimate_semesters_to_graduation(self, student_id: int, credits_per_semester: int = 18) -> Dict:
        """
        Ước tính số kỳ còn lại đến tốt nghiệp
        
        Args:
            student_id: ID sinh viên
            credits_per_semester: Số tín chỉ trung bình mỗi kỳ
            
        Returns:
            Dict with estimation details
        """
        gap_analysis = self.generate_gap_analysis(student_id)
        if "error" in gap_analysis:
            return gap_analysis
        
        missing_credits = gap_analysis["missing_credits"]
        
        if missing_credits <= 0:
            return {
                "semesters_remaining": 0,
                "status": "ready_to_graduate",
                "message": "Sinh viên đã đủ điều kiện tốt nghiệp"
            }
        
        # Calculate semesters needed
        semesters_needed = (missing_credits + credits_per_semester - 1) // credits_per_semester
        
        return {
            "semesters_remaining": semesters_needed,
            "missing_credits": missing_credits,
            "credits_per_semester": credits_per_semester,
            "status": "on_track" if semesters_needed <= 4 else "delayed",
            "message": f"Cần {semesters_needed} kỳ nữa với {credits_per_semester} tín/kỳ",
            "can_graduate": gap_analysis["can_graduate"],
            "issues_count": len(gap_analysis["issues"])
        }
