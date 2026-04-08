"""
Task Runner - Background worker that processes pending AI tasks
Integrates TaskOrchestrator with PlanningAgent/ReActAgent to execute tasks automatically.
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import Text, and_, cast
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.task import Task, TaskStatus, TaskPriority, TaskType
from app.services.task_orchestrator import TaskOrchestrator
from app.agents.langgraph_react_agent import ReActAgent
from app.services.openrouter_ai import openrouter_service

logger = logging.getLogger(__name__)


class TaskRunner:
    """
    Background task runner that:
    1. Picks up pending tasks from the queue
    2. Executes them using ReAct Agent
    3. Updates task status and results
    """

    def __init__(self):
        self.is_running = False
        self.poll_interval = 30  # seconds between checks
        self.max_concurrent = 2  # max parallel tasks
        self._task: Optional[asyncio.Task] = None
        self.react_agent = ReActAgent()

    async def start(self):
        """Start the background task runner loop"""
        if self.is_running:
            logger.warning("TaskRunner already running")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("🚀 TaskRunner started - polling every %ds", self.poll_interval)

    async def stop(self):
        """Stop the background task runner"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 TaskRunner stopped")

    async def _run_loop(self):
        """Main loop: periodically check for and execute pending tasks"""
        while self.is_running:
            try:
                await self._process_pending_tasks()
            except Exception as e:
                logger.error(f"TaskRunner loop error: {e}")
            
            await asyncio.sleep(self.poll_interval)

    async def run_task_now(self, task_id: int):
        """Immediately trigger execution for a specific task"""
        db: Session = SessionLocal()
        try:
            orchestrator = TaskOrchestrator(db)
            task = orchestrator.get_task(task_id)
            if not task:
                logger.error(f"Task {task_id} not found for on-demand execution")
                return
            
            # Ensure task is in ACTING state (already approved or forced)
            if task.status != TaskStatus.ACTING:
                logger.warning(f"Task {task_id} is in status {task.status.value}, transitioning to ACTING to run now")
                orchestrator.transition_task(task_id, TaskStatus.ACTING, notes="Forced execution via run_task_now")
            
            await self._execute_task(db, orchestrator, task)
        except Exception as e:
            logger.error(f"🚨 On-demand task {task_id} failed: {e}")
        finally:
            db.close()

    async def _process_pending_tasks(self):
        """Pick up approved tasks (ACTING status) and execute them"""
        db: Session = SessionLocal()
        try:
            orchestrator = TaskOrchestrator(db)
            
            # 1. Pick up tasks already APPROVED (ACTING status)
            acting_tasks = db.query(Task).filter(
                Task.status == TaskStatus.ACTING
            ).order_by(Task.updated_at.asc()).limit(self.max_concurrent).all()

            # 2. Pick up OPEN tasks that have AUTO_EXECUTE enabled (Full Agentic Mode)
            # This bypasses the WAITING_APPROVAL step
            if db.bind and db.bind.dialect.name == "postgresql":
                auto_execute_filter = cast(Task.extra_data, JSONB).contains({"auto_execute": True})
            else:
                # SQLite fallback: JSON is stored as text underneath.
                auto_execute_filter = cast(Task.extra_data, Text).contains('"auto_execute": true')

            auto_tasks = db.query(Task).filter(
                and_(
                    Task.status == TaskStatus.OPEN,
                    auto_execute_filter
                )
            ).order_by(Task.updated_at.asc()).limit(self.max_concurrent - len(acting_tasks)).all()

            # Auto-approve these tasks
            for t in auto_tasks:
                logger.info(f"🤖 AUTO-EXECUTE: Task #{t.id} has auto_execute=True. Bypassing approval.")
                orchestrator.transition_task(t.id, TaskStatus.ACTING, notes="Auto-approved by Full Agentic system")

            all_to_run = acting_tasks + auto_tasks
            if not all_to_run:
                return

            logger.info(f"📋 Found {len(all_to_run)} tasks to execute ({len(acting_tasks)} approved, {len(auto_tasks)} auto)")

            for task in all_to_run:
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        await self._execute_task(db, orchestrator, task)
                        break  # Success, exit retry loop
                    except Exception as e:
                        error_msg = str(e)
                        is_retryable = any(keyword in error_msg.lower() for keyword in 
                            ['timeout', 'connection', 'network', 'rate limit', 'quota', 'unavailable'])
                        
                        if is_retryable and attempt < max_retries - 1:
                            wait_time = 2 ** attempt  # Exponential backoff
                            logger.warning(f"Task {task.id} failed (attempt {attempt + 1}/{max_retries}): {error_msg}. Retrying in {wait_time}s...")
                            await asyncio.sleep(wait_time)
                        else:
                            logger.error(f"Task {task.id} execution failed after {attempt + 1} attempts: {e}")
                            try:
                                orchestrator.fail_task(task.id, str(e))
                            except Exception:
                                pass
                            break  # Give up after max retries or non-retryable error

        finally:
            db.close()

    async def _execute_task(self, db: Session, orchestrator: TaskOrchestrator, task: Task):
        """Execute an approved task (already in ACTING status) using ReAct Agent"""
        logger.info(f"⚙️ Executing approved task #{task.id}: {task.title}")

        # Refresh status after transitions so runtime guard receives latest approval state.
        try:
            db.refresh(task)
        except Exception:
            latest_task = orchestrator.get_task(task.id)
            if latest_task is not None:
                task = latest_task

        # CRITICAL: Set db on tool_registry so tools can query the database
        from app.services.agent_tools import tool_registry
        tool_registry.set_db(db)

        # Mark task as started
        task.started_at = datetime.utcnow()
        task.add_action("execution_started", {"runner": "TaskRunner"})
        db.commit()

        # Build context from task data
        context = self._build_task_context(db, task)

        # Build query including plan steps if available
        query = self._build_task_query(task)
        
        logger.info(f"📝 Task #{task.id} query:\n{query[:300]}...")
        
        try:
            trace = await self.react_agent.run(query, context, model_preference="fast")
            
            # 🧠 AGENTIC UPGRADE: Capture detailed "Thoughts" and traces for the UI
            agent_thoughts = []
            if trace.steps:
                for s in trace.steps:
                    if s.thought:
                        step_no = getattr(s, "step_number", None)
                        if step_no is None:
                            step_no = getattr(s, "step", 0)
                        agent_thoughts.append({
                            "step": step_no,
                            "thought": s.thought,
                            "action": s.action,
                            "action_input": s.action_input,
                            "timestamp": datetime.utcnow().isoformat()
                        })
                
                # Store structured trace and thoughts on task for real-time Display
                task.extra_data = task.extra_data or {}
                task.extra_data["agent_trace"] = trace.to_dict()
                task.extra_data["agent_thoughts"] = agent_thoughts
                from sqlalchemy.orm.attributes import flag_modified
                flag_modified(task, "extra_data")
            
            if trace.success and trace.final_answer:
                # Update plan steps to completed
                if task.plan_data and task.plan_data.get("steps"):
                    for step in task.plan_data["steps"]:
                        step["status"] = "completed"
                        step["completed_at"] = datetime.utcnow().isoformat()
                    flag_modified(task, "plan_data")
                
                # Track tools used
                tools_used = []
                for s in trace.steps:
                    if s.action and s.action != "Final Answer":
                        tools_used.append(s.action)
                task.tools_used = tools_used
                
                # Task completed successfully
                orchestrator.complete_task(
                    task.id,
                    success=True,
                    result=trace.final_answer
                )
                logger.info(f"✅ Agentic Task #{task.id} success ({len(trace.steps)} steps). Reasoning: {len(agent_thoughts)} thoughts captured.")
            else:
                # Task failed
                error_msg = trace.error or "Agent không thể hoàn thành chuỗi hành động được giao"
                orchestrator.fail_task(task.id, error_msg)
                logger.warning(f"❌ Agentic Task #{task.id} failed: {error_msg}")

        except Exception as e:
            orchestrator.fail_task(task.id, f"Execution error: {str(e)}")
            logger.error(f"❌ Task #{task.id} execution error: {e}")
        finally:
            # Clean up db reference from tool_registry
            tool_registry.set_db(None)

    def _build_task_context(self, db: Session, task: Task) -> dict:
        """Build context dict for task execution"""
        context = {}

        # If task has a student, include student info
        if task.student_id:
            from app.models.student import Student
            student = db.query(Student).filter(Student.id == task.student_id).first()
            if student:
                context["student_info"] = {
                    "student_id": student.id,
                    "student_code": student.student_code,
                    "full_name": student.user.full_name if student.user else None,
                    "major": student.major.name if student.major else None,
                    "gpa_4": student.gpa_4,
                    "gpa_10": student.gpa_10,
                    "credits_earned": student.total_credits_earned,
                    "credits_required": student.cohort.total_credits if student.cohort else 120,
                    "current_semester": student.current_semester,
                    "academic_status": student.academic_status,
                }

                # Also fetch goals for this student's user
                if student.user:
                    try:
                        from app.services.goal_service import GoalService
                        goal_svc = GoalService(db)
                        goals = goal_svc.get_active_goals(student.user.id)
                        context["active_goals"] = [
                            {
                                "title": g.title,
                                "type": g.goal_type.value if hasattr(g.goal_type, 'value') else str(g.goal_type),
                                "progress": g.progress,
                            }
                            for g in goals
                        ]
                    except Exception as e:
                        logger.warning(f"Failed to fetch goals for task: {e}")

        # Add extra_data from task
        if task.extra_data:
            context.update(task.extra_data)

        is_acting = task.status == TaskStatus.ACTING
        approval_state = "approved" if is_acting else "unapproved"
        if task.extra_data and task.extra_data.get("auto_execute") and is_acting:
            approval_state = "auto_approved"

        # Worker-owned execution metadata for runtime safety guard.
        context["agent_execution"] = {
            "source": "task_runner",
            "execution_id": f"task:{task.id}",
            "task_id": task.id,
            "task_status": task.status.value if task.status else None,
            "allow_side_effect_tools": is_acting,
            "approval_state": approval_state,
        }

        return context

    def _build_task_query(self, task: Task) -> str:
        """Convert task into a natural language query for the Agent"""
        query_parts = [f"🎯 NHIỆM VỤ: {task.title}"]
        
        if task.description:
            query_parts.append(f"📝 Mô tả: {task.description}")

        # Include approved plan steps
        if task.plan_data and task.plan_data.get("steps"):
            query_parts.append("\n📋 KẾ HOẠCH ĐÃ ĐƯỢC DUYỆT (thực hiện từng bước):")
            for step in task.plan_data["steps"]:
                status_icon = "✅" if step.get("status") == "completed" else "⬜"
                query_parts.append(f"  {status_icon} Bước {step['step_number']}: {step['description']}")

        # Add specific instructions based on task type
        type_instructions = {
            TaskType.TUVAN_DANGKY: """Hãy thực hiện từng bước đăng ký trong kế hoạch:
- Nếu bước có tool="execute_enrollment" và params → Gọi tool execute_enrollment với params đó
- Tool execute_enrollment sẽ TẠO enrollment record THẬT vào database
- Kiểm tra kết quả từ tool (success/conflict/full/prerequisite_missing)
- Report lại cho user chi tiết từng bước""",
            TaskType.CANHBAO_VANG: "Hãy kiểm tra tình trạng vắng học và đưa ra cảnh báo cụ thể.",
            TaskType.CANHBAO_HOCVU: "Hãy dùng tool query_student_info để phân tích tình trạng học vụ và đề xuất cải thiện.",
            TaskType.HEN_GAP_CVHT: "Hãy sắp xếp lịch hẹn gặp cố vấn học tập.",
            TaskType.XU_LY_KHIEU_NAI: "Hãy kiểm tra và xử lý khiếu nại này.",
            TaskType.THONG_BAO_LOP: "Hãy soạn thông báo cho lớp học.",
            TaskType.NHAC_DEADLINE: "Hãy kiểm tra các deadline sắp tới và nhắc nhở.",
            TaskType.BAO_CAO_DINH_KY: "Hãy dùng tools để tổng hợp báo cáo định kỳ.",
            TaskType.TU_VAN_CHUNG: "Hãy dùng tool query_student_info và query_grades để phân tích và đưa ra lời khuyên cụ thể.",
            TaskType.KHAC: "Hãy xử lý yêu cầu này với thông tin chi tiết.",
        }
        
        instruction = type_instructions.get(task.task_type, "Hãy xử lý yêu cầu này.")
        
        # Override/augment instruction for goal-tracking tasks regardless of task_type
        task_text = f"{task.title} {task.description or ''}".lower()
        is_goal_task = any(kw in task_text for kw in [
            'mục tiêu', 'theo dõi', 'gpa', 'target gpa', 'đạt gpa',
            'manage_goals', 'goal', 'tăng gpa', 'cải thiện gpa'
        ])
        if is_goal_task:
            # Extract GPA value from title if present
            import re as _re
            gpa_match = _re.search(r'(\d+[.,]\d+)', task.title)
            gpa_val = gpa_match.group(1).replace(',', '.') if gpa_match else "3.6"
            instruction = f"""Đây là task theo dõi mục tiêu GPA. Thực hiện ĐÚNG THỨ TỰ:
BƯỚC 1 - TẠO MỤC TIÊU (BẮT BUỘC): Gọi manage_goals với:
  Action: manage_goals
  Action Input: {{"student_id": <student_id>, "action": "create", "title": "Đạt GPA {gpa_val} cuối kỳ", "goal_type": "gpa_target", "target_value": "{{\\"gpa\\": {gpa_val}}}"}}
BƯỚC 2 - XÁC NHẬN: Gọi manage_goals action="list" để xác nhận mục tiêu đã được tạo.
BƯỚC 3 - PHÂN TÍCH: Gọi query_student_info để lấy GPA hiện tại, sau đó đưa ra lời khuyên cụ thể để đạt mục tiêu.
QUAN TRỌNG: Bước 1 là BẮT BUỘC - PHẢI gọi manage_goals để tạo mục tiêu trong DB."""
        
        query_parts.append(f"\n🔧 HƯỚNG DẪN THỰC THI (AGENTIC MODE):")
        query_parts.append(f"- {instruction}")
        query_parts.append("- Hãy suy luận (Thought) kĩ trước mỗi hành động.")
        query_parts.append("- BẮT BUỘC dùng tiếng Việt trong toàn bộ nội dung: Thought, Action Input mô tả, và Final Answer.")
        query_parts.append("- Không trả lời bằng tiếng Anh trừ khi là mã, tên hàm/tool, hoặc thuật ngữ kỹ thuật bắt buộc.")
        query_parts.append("- THỰC HIỆN TỪNG BƯỚC trong kế hoạch đã được duyệt ở trên.")
        query_parts.append("- Sau khi hoàn thành hết các bước, hãy tổng hợp kết quả CUỐI CÙNG (Final Answer).")

        return "\n".join(query_parts)

    # ── Manual trigger (can be called from API) ──
    async def run_task_now(self, task_id: int) -> dict:
        """Manually trigger execution of a specific task"""
        db: Session = SessionLocal()
        try:
            orchestrator = TaskOrchestrator(db)
            task = orchestrator.get_task(task_id)

            if not task:
                return {"success": False, "error": "Task not found"}

            # Allow execution from these states
            allowed_states = [TaskStatus.ACTING, TaskStatus.WAITING_APPROVAL, TaskStatus.OPEN, TaskStatus.FAILED]
            if task.status not in allowed_states:
                return {"success": False, "error": f"Task is in {task.status.value} state, cannot execute"}

            # Transition to ACTING if needed
            if task.status == TaskStatus.WAITING_APPROVAL:
                orchestrator.transition_task(task_id, TaskStatus.ACTING, notes="Manual run - auto-approved")
            elif task.status == TaskStatus.OPEN:
                orchestrator.transition_task(task_id, TaskStatus.ACTING, notes="Manual run - direct execution")
            elif task.status == TaskStatus.FAILED:
                orchestrator.retry_failed_task(task_id)
                orchestrator.transition_task(task_id, TaskStatus.ACTING, notes="Retry - re-executing")

            await self._execute_task(db, orchestrator, task)

            # Refresh task
            db.refresh(task)
            return {
                "success": True,
                "task_id": task.id,
                "status": task.status.value,
                "result": task.result,
            }

        except Exception as e:
            logger.error(f"run_task_now error: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()


# Global singleton
task_runner = TaskRunner()
