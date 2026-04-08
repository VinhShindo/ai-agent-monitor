"""
Plan Executor Worker - Autonomous Sequential Plan Execution
Executes multi-step plans automatically with dependency handling and rollback
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.agent_plan import AgentPlan, PlanStatus, StepStatus
from app.services.plan_service import PlanService
from app.agents.langgraph_react_agent import ReActAgent
from app.services.agent_tools import tool_registry

logger = logging.getLogger(__name__)


class PlanExecutorWorker:
    """
    Autonomous plan executor that:
    1. Picks up active plans that need execution
    2. Executes steps sequentially with dependency handling
    3. Handles failures with retry and rollback
    4. Supports conditional branching
    """

    def __init__(self):
        self.is_running = False
        self.poll_interval = 300  # 5 minutes
        self._task: Optional[asyncio.Task] = None
        self.react_agent = ReActAgent()

    async def start(self):
        """Start the plan executor worker loop"""
        if self.is_running:
            logger.warning("PlanExecutorWorker already running")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("📋 PlanExecutorWorker started - checking plans every %d seconds", self.poll_interval)

    async def stop(self):
        """Stop the plan executor worker"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 PlanExecutorWorker stopped")

    async def _run_loop(self):
        """Main loop: periodically execute active plans"""
        while self.is_running:
            try:
                await self._execute_active_plans()
            except Exception as e:
                logger.error(f"PlanExecutorWorker loop error: {e}")
                import traceback
                traceback.print_exc()
            
            await asyncio.sleep(self.poll_interval)

    async def _execute_active_plans(self):
        """Execute all active plans that need execution"""
        db: Session = SessionLocal()
        try:
            plan_service = PlanService(db)
            
            # Get active plans that have started
            active_plans = db.query(AgentPlan).filter(
                AgentPlan.status == PlanStatus.ACTIVE,
                AgentPlan.started_at.isnot(None)
            ).all()

            if not active_plans:
                return

            logger.info(f"📋 PlanExecutor: Found {len(active_plans)} active plans")

            executed_count = 0

            for plan in active_plans:
                try:
                    # Set db on tool registry
                    tool_registry.set_db(db)

                    # Execute next pending step
                    result = await self._execute_next_step(db, plan)
                    
                    if result and result.get("executed"):
                        executed_count += 1

                except Exception as e:
                    logger.error(f"Error executing plan {plan.id}: {e}")
                    # Mark plan as failed
                    plan.status = PlanStatus.FAILED
                    plan.extra_data = plan.extra_data or {}
                    plan.extra_data["error"] = str(e)
                    from sqlalchemy.orm.attributes import flag_modified
                    flag_modified(plan, "extra_data")
                    db.commit()

            if executed_count > 0:
                logger.info(f"✅ PlanExecutor: Executed {executed_count} steps")

        finally:
            db.close()

    async def _execute_next_step(self, db: Session, plan: AgentPlan) -> Dict:
        """
        Execute the next pending step in the plan
        Returns: Dict with execution result
        """
        # Find next pending step
        next_step = None
        next_step_index = None
        
        for i, step in enumerate(plan.steps):
            if step.get("status") == StepStatus.PENDING.value:
                next_step = step
                next_step_index = i
                break

        if not next_step:
            # No pending steps, check if plan is complete
            all_done = all(
                s["status"] in [StepStatus.DONE.value, StepStatus.SKIPPED.value]
                for s in plan.steps
            )
            
            if all_done:
                # Complete the plan
                plan.status = PlanStatus.COMPLETED
                plan.completed_at = datetime.utcnow()
                plan.progress = 100
                db.commit()
                logger.info(f"  🎉 Plan {plan.id} completed!")
                
            return {"executed": False, "reason": "no_pending_steps"}

        logger.info(f"  ▶️ Executing plan {plan.id}, step {next_step_index + 1}/{len(plan.steps)}: {next_step['title']}")

        # Check dependencies (if step has dependencies field)
        dependencies = next_step.get("dependencies", [])
        if dependencies:
            for dep_index in dependencies:
                dep_step = plan.steps[dep_index] if dep_index < len(plan.steps) else None
                if dep_step and dep_step.get("status") != StepStatus.DONE.value:
                    logger.info(f"  ⏸️ Step {next_step_index} blocked: waiting for step {dep_index}")
                    # Mark as blocked
                    self._update_step_status(db, plan, next_step_index, StepStatus.BLOCKED, 
                                           f"Waiting for step {dep_index}")
                    return {"executed": False, "reason": "dependencies_not_met"}

        # Mark step as running
        self._update_step_status(db, plan, next_step_index, StepStatus.RUNNING)

        # Execute the step
        try:
            # Build context for execution
            context = self._build_step_context(db, plan, next_step)

            # Execute using ReAct agent or direct tool call
            if next_step.get("tool") and next_step.get("params"):
                # Direct tool execution
                result = await self._execute_tool(
                    db=db,
                    tool_name=next_step["tool"],
                    params=next_step["params"],
                    context=context,
                )
            else:
                # Use ReAct agent for complex steps
                query = self._build_step_query(plan, next_step)
                trace = await self.react_agent.run(query, context, model_preference="fast")
                
                result = {
                    "success": trace.success,
                    "answer": trace.final_answer,
                    "steps_taken": len(trace.steps)
                }

            # Update step status based on result
            if result.get("success"):
                self._update_step_status(db, plan, next_step_index, StepStatus.DONE,
                                       result=result)
                logger.info(f"    ✅ Step {next_step_index + 1} completed")
            else:
                # Retry logic
                retries = next_step.get("retries", 0)
                max_retries = next_step.get("max_retries", 2)
                
                if retries < max_retries:
                    # Retry
                    next_step["retries"] = retries + 1
                    next_step["status"] = StepStatus.PENDING.value
                    from sqlalchemy.orm.attributes import flag_modified
                    flag_modified(plan, "steps")
                    db.commit()
                    logger.warning(f"    ⚠️ Step {next_step_index + 1} failed, retry {retries + 1}/{max_retries}")
                else:
                    # Check if step is optional
                    if next_step.get("optional", False):
                        self._update_step_status(db, plan, next_step_index, StepStatus.SKIPPED,
                                               f"Failed after {retries} retries, but optional")
                        logger.warning(f"    ⏭️ Step {next_step_index + 1} skipped (optional)")
                    else:
                        # Critical failure
                        self._update_step_status(db, plan, next_step_index, StepStatus.FAILED,
                                               result=result)
                        
                        # Rollback if needed
                        if next_step.get("rollback_on_fail", False):
                            await self._rollback_plan(db, plan, next_step_index, context=context)
                        
                        # Fail the entire plan if critical
                        if not next_step.get("continue_on_fail", False):
                            plan.status = PlanStatus.FAILED
                            db.commit()
                            logger.error(f"    ❌ Plan {plan.id} failed at step {next_step_index + 1}")
                            return {"executed": True, "success": False, "reason": "step_failed"}

            # Update plan progress
            completed_steps = sum(
                1 for s in plan.steps 
                if s["status"] in [StepStatus.DONE.value, StepStatus.SKIPPED.value]
            )
            plan.progress = int((completed_steps / len(plan.steps)) * 100)
            plan.current_step = next_step_index + 1
            db.commit()

            return {"executed": True, "success": True, "step_index": next_step_index}

        except Exception as e:
            logger.error(f"    ❌ Step {next_step_index + 1} execution error: {e}")
            self._update_step_status(db, plan, next_step_index, StepStatus.FAILED,
                                   f"Execution error: {str(e)}")
            
            # Check if should fail plan
            if not next_step.get("continue_on_fail", False):
                plan.status = PlanStatus.FAILED
                db.commit()
            
            return {"executed": True, "success": False, "error": str(e)}

    def _update_step_status(
        self, 
        db: Session, 
        plan: AgentPlan, 
        step_index: int, 
        status: StepStatus, 
        reason: str = None,
        result: Dict = None
    ):
        """Update step status and metadata"""
        if step_index >= len(plan.steps):
            return

        step = plan.steps[step_index]
        step["status"] = status.value
        
        if status == StepStatus.RUNNING:
            step["started_at"] = datetime.utcnow().isoformat()
        elif status in [StepStatus.DONE, StepStatus.FAILED, StepStatus.SKIPPED]:
            step["completed_at"] = datetime.utcnow().isoformat()
        
        if reason:
            step["reason"] = reason
        
        if result:
            step["result"] = result

        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(plan, "steps")
        db.commit()

    async def _execute_tool(
        self,
        db: Session,
        tool_name: str,
        params: Dict,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict:
        """Execute a tool directly"""
        tool = tool_registry.get_tool(tool_name)
        if not tool:
            return {"success": False, "error": f"Tool {tool_name} not found"}

        try:
            guard_error = self.react_agent._validate_side_effect_execution(tool_name, context)
            if guard_error:
                return {
                    "success": False,
                    "tool": tool_name,
                    "error": guard_error,
                    "error_type": "guard_blocked",
                }

            execute_params = dict(params or {})

            # Add db to params if tool needs it
            if "db" in tool.function.__code__.co_varnames:
                execute_params["db"] = db

            if context:
                execute_params["context"] = context

            tool_result = await tool.execute(**execute_params)
            success = bool(tool_result.get("success"))

            response = {
                "success": success,
                "tool": tool_name,
                "result": tool_result.get("result"),
            }
            if not success:
                response["error"] = tool_result.get("error") or f"Tool {tool_name} failed"
                response["error_type"] = tool_result.get("error_type", "tool_error")

            return response

        except Exception as e:
            logger.error(f"Tool {tool_name} execution error: {e}")
            return {
                "success": False,
                "tool": tool_name,
                "error": str(e)
            }

    def _build_step_context(self, db: Session, plan: AgentPlan, step: Dict) -> Dict:
        """Build context for step execution"""
        context = {
            "user_id": plan.user_id,
            "plan_id": plan.id,
            "plan_title": plan.title,
            "step_title": step.get("title"),
            "step_description": step.get("description"),
        }

        # Add plan context data
        if plan.context_data:
            context.update(plan.context_data)

        # Add previous step results
        completed_steps = [s for s in plan.steps if s["status"] == StepStatus.DONE.value]
        if completed_steps:
            context["previous_results"] = [s.get("result") for s in completed_steps[-3:]]  # Last 3

        linked_task_status = None
        allow_side_effect_tools = False
        if plan.task_id:
            from app.models.task import Task, TaskStatus

            linked_task = db.query(Task).filter(Task.id == plan.task_id).first()
            if linked_task and linked_task.status:
                linked_task_status = linked_task.status.value
                allow_side_effect_tools = linked_task.status == TaskStatus.ACTING and plan.status == PlanStatus.ACTIVE

        approval_state = "approved" if allow_side_effect_tools else "unapproved"
        context["agent_execution"] = {
            "source": "plan_executor_worker",
            "execution_id": f"plan:{plan.id}",
            "plan_id": plan.id,
            "task_id": plan.task_id,
            "plan_status": plan.status.value if plan.status else None,
            "task_status": linked_task_status,
            "allow_side_effect_tools": allow_side_effect_tools,
            "approval_state": approval_state,
        }

        return context

    def _build_step_query(self, plan: AgentPlan, step: Dict) -> str:
        """Build query/prompt for step execution"""
        query = f"""Execute the following step from plan '{plan.title}':

Step: {step['title']}
Description: {step.get('description', 'No description')}

Please execute this step and provide the result."""

        return query

    async def _rollback_plan(
        self,
        db: Session,
        plan: AgentPlan,
        failed_step_index: int,
        context: Optional[Dict[str, Any]] = None,
    ):
        """Rollback plan by undoing completed steps"""
        logger.warning(f"  🔙 Rolling back plan {plan.id} from step {failed_step_index}")

        # Reverse completed steps before failed step
        for i in range(failed_step_index - 1, -1, -1):
            step = plan.steps[i]
            
            if step["status"] != StepStatus.DONE.value:
                continue

            # Check if step has undo action
            undo_action = step.get("undo_action")
            if undo_action:
                try:
                    logger.info(f"    ↩️ Undoing step {i + 1}: {step['title']}")
                    
                    # Execute undo action
                    if undo_action.get("tool"):
                        await self._execute_tool(
                            db=db,
                            tool_name=undo_action["tool"],
                            params=undo_action.get("params", {}),
                            context=context,
                        )
                    
                    step["undone"] = True
                except Exception as e:
                    logger.error(f"Failed to undo step {i + 1}: {e}")

        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(plan, "steps")
        db.commit()


# Global singleton instance
plan_executor_worker = PlanExecutorWorker()
