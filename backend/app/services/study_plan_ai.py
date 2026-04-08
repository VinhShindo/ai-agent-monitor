import json
from typing import Any, Dict, List, Optional

from app.models.student import Student
from app.schemas.student import (
    AIStudyPlan,
    StudyPlanDependency,
    StudyPlanMilestone,
    StudyPlanNode,
    StudyPlanRecommendation,
    CareerPath,
)
from app.services.openrouter_ai import openrouter_service


class StudyPlanAIService:
    """Generate enriched study plan timelines via OpenRouter AI."""

    async def generate_plan(
        self,
        student: Student,
        plan_context: Dict[str, Any],
    ) -> Optional[AIStudyPlan]:
        prompt = self._build_prompt(student, plan_context)

        try:
            response = await openrouter_service.generate_content(prompt)
            payload = self._extract_json(response)
            if payload:
                return AIStudyPlan(**payload)
        except Exception as exc:  # pragma: no cover - best effort logging
            print(f"StudyPlanAIService error: {exc}")

        return self._build_fallback_plan(plan_context)

    def _build_prompt(self, student: Student, plan_context: Dict[str, Any]) -> str:
        student_profile = {
            "student_code": student.student_code,
            "current_semester": student.current_semester,
            "credits_earned": student.total_credits_earned,
            "gpa_4": student.gpa_4,
            "gpa_10": student.gpa_10,
            "academic_status": student.academic_status,
            "major": student.major.name if student.major else None,
            "cohort": student.cohort.code if student.cohort else None,
        }

        schema_description = (
            "JSON schema:\n"
            "{\n"
            "  \"overview\": string,\n"
            "  \"timeline\": [\n"
            "    {\n"
            "      \"id\": string,\n"
            "      \"title\": string,\n"
            "      \"semester\": string (ví dụ: 'HK3'),\n"
            "      \"description\": string,\n"
            "      \"status\": 'completed'|'in-progress'|'upcoming',\n"
            "      \"credits\": number,\n"
            "      \"skills\": [string],\n"
            "      \"career_roles\": [string],\n"
            "      \"milestones\": [\n"
            "        {\"label\": string, \"deadline\": string, \"milestone_type\": string}\n"
            "      ]\n"
            "    }\n"
            "  ],\n"
            "  \"dependencies\": [\n"
            "    {\"source\": string, \"target\": string, \"label\": string}\n"
            "  ],\n"
            "  \"recommendations\": [\n"
            "    {\"focus_area\": string, \"summary\": string, \"actions\": [string], \"priority\": 'high'|'medium'|'low'}\n"
            "  ],\n"
            "  \"career_paths\": [\n"
            "    {\n"
            "      \"role\": string,\n"
            "      \"readiness\": string,\n"
            "      \"description\": string,\n"
            "      \"unlocked_after\": [string],\n"
            "      \"key_skills\": [string],\n"
            "      \"suggested_actions\": [string],\n"
            "      \"hiring_trend\": string\n"
            "    }\n"
            "  ]\n"
            "}\n"
        )

        instructions = (
            "Bạn là AI cố vấn học tập."
            " Tạo kế hoạch học tập dạng timeline rõ ràng dựa trên dữ liệu đầu vào ở dưới."
            " Nhấn mạnh các cột mốc quan trọng, kỹ năng đạt được và phụ thuộc giữa các học kỳ."
            " Đối với mỗi node timeline, bổ sung career_roles cho biết các vị trí hoặc cơ hội nghề nghiệp sau khi hoàn tất giai đoạn đó."
            " Cuối cùng hãy mô tả tối thiểu 2 lộ trình nghề nghiệp trong career_paths, nêu rõ điều kiện mở khóa và hành động gợi ý."
            " Chỉ trả về JSON hợp lệ theo schema đã cho, không có giải thích thêm."
        )

        context_dump = json.dumps(plan_context, ensure_ascii=False)

        return (
            f"{instructions}\n\n"
            f"Hồ sơ sinh viên: {json.dumps(student_profile, ensure_ascii=False)}\n\n"
            f"{schema_description}\n"
            f"Dữ liệu đầu vào:\n{context_dump}\n\n"
            "Trả về JSON duy nhất phù hợp schema."
        )

    def _extract_json(self, response_text: str) -> Optional[Dict[str, Any]]:
        if not response_text:
            return None

        text = response_text.strip()
        if text.startswith("```"):
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1:
                text = text[start : end + 1]

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Attempt to locate first JSON object manually
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            fragment = text[start : end + 1]
            try:
                return json.loads(fragment)
            except json.JSONDecodeError:
                return None
        return None

    def _build_fallback_plan(self, plan_context: Dict[str, Any]) -> Optional[AIStudyPlan]:
        semesters: List[Dict[str, Any]] = plan_context.get("semesters", [])
        if not semesters:
            return None

        timeline: List[StudyPlanNode] = []
        dependencies: List[StudyPlanDependency] = []

        previous_node_id: Optional[str] = None
        for index, semester in enumerate(semesters[:6], start=1):
            semester_label = semester.get("semester")
            courses = semester.get("courses", [])
            status = self._infer_semester_status(courses)
            node_id = f"sem-{semester_label}"

            gained_skills = [course.get("course_name") for course in courses][:3]
            milestone = StudyPlanMilestone(
                label=f"Hoàn tất học kỳ {semester_label}",
                milestone_type="checkpoint",
                deadline=None,
            )

            description = (
                f"Tập trung hoàn thiện {len(courses)} môn, ưu tiên các môn bắt buộc"
                if courses
                else "Không có môn học trong học kỳ này"
            )

            career_roles = self._infer_career_roles(index)

            timeline.append(
                StudyPlanNode(
                    id=node_id,
                    title=f"Học kỳ {semester_label}",
                    semester=f"HK{semester_label}",
                    description=description,
                    status=status,
                    credits=sum(course.get("credits", 0) for course in courses),
                    skills=[skill for skill in gained_skills if skill],
                    milestones=[milestone],
                    career_roles=career_roles,
                )
            )

            if previous_node_id:
                dependencies.append(
                    StudyPlanDependency(
                        source=previous_node_id,
                        target=node_id,
                        label="Hoàn thành học kỳ trước",
                    )
                )
            previous_node_id = node_id

        progress = plan_context.get("progress_percent", 0)
        recommendations = [
            StudyPlanRecommendation(
                focus_area="Tiến độ tín chỉ",
                summary="Duy trì nhịp độ học tập ổn định và tránh dồn môn cuối khóa",
                actions=[
                    "Ưu tiên hoàn tất các môn nền tảng đang còn kế hoạch",
                    "Theo dõi số tín chỉ đạt được mỗi học kỳ",
                ],
                priority="medium" if progress >= 40 else "high",
            ),
            StudyPlanRecommendation(
                focus_area="Kỹ năng chuyên sâu",
                summary="Xen kẽ môn chuyên ngành và môn kỹ năng mềm để cân bằng",
                actions=[
                    "Bổ sung workshop/khoá ngắn hạn song song học phần",
                    "Ghi chú rõ milestone quan trọng (PBL, thực tập, đồ án)",
                ],
                priority="medium",
            ),
        ]

        career_paths = self._build_career_paths(timeline)

        return AIStudyPlan(
            overview="Bản kế hoạch được tạo tự động dựa trên CTĐT và tiến độ hiện tại.",
            timeline=timeline,
            dependencies=dependencies,
            recommendations=recommendations,
            career_paths=career_paths,
        )

    def _infer_semester_status(self, courses: List[Dict[str, Any]]) -> str:
        if not courses:
            return "upcoming"
        statuses = {course.get("status", "planned") for course in courses}
        if statuses == {"completed"}:
            return "completed"
        if "in-progress" in statuses or "current" in statuses:
            return "in-progress"
        if "planned" in statuses or "upcoming" in statuses:
            return "upcoming"
        return "upcoming"

    def _infer_career_roles(self, index: int) -> List[str]:
        mapping = {
            1: ["IT Support Intern"],
            2: ["Junior Web Developer"],
            3: ["Backend Intern", "QA Intern"],
            4: ["Frontend Developer", "Mobile Developer"],
            5: ["Fullstack Developer", "DevOps Intern"],
            6: ["AI Research Intern", "Data Analyst"],
        }
        return mapping.get(index, ["Software Engineer Trainee"])

    def _build_career_paths(self, timeline: List[StudyPlanNode]) -> List[CareerPath]:
        if not timeline:
            return []

        checkpoints = [node.id for node in timeline]
        mid_point = checkpoints[len(checkpoints) // 2] if checkpoints else "sem-1"
        final_point = checkpoints[-1]

        return [
            CareerPath(
                role="Junior Software Engineer",
                readiness="Sau khi hoàn tất nền tảng",
                description="Tập trung backend/web với trọng tâm kỹ năng lập trình, cấu trúc dữ liệu và teamwork.",
                unlocked_after=[mid_point],
                key_skills=["OOP", "Web Development", "Git"],
                suggested_actions=[
                    "Tham gia dự án mã nguồn mở nhỏ",
                    "Hoàn thiện CV với các sản phẩm học kỳ",
                ],
                hiring_trend="Nhu cầu cao tại các doanh nghiệp outsource và startup",
            ),
            CareerPath(
                role="Machine Learning Engineer Intern",
                readiness="Khi đã hoàn tất các học phần AI/ML",
                description="Lộ trình tập trung AI, cần nền tảng xác suất - thống kê và dự án thực tế.",
                unlocked_after=[final_point],
                key_skills=["Python", "ML Workflow", "Data Processing"],
                suggested_actions=[
                    "Thực hiện mini project phân loại/forecast",
                    "Tham gia lab nghiên cứu của khoa hoặc CLB AI",
                ],
                hiring_trend="Doanh nghiệp công nghệ và fintech đang mở rộng đội ngũ AI",
            ),
        ]


study_plan_ai_service = StudyPlanAIService()
