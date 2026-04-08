"""
Action Executor Worker - Background worker that executes approved agent actions
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional, List
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.agent_action import AgentAction, ActionStatus
from app.services.action_service import ActionService

logger = logging.getLogger(__name__)


class ActionExecutorWorker:
    """
    Background worker that:
    1. Periodically polls for APPROVED or SCHEDULED actions
    2. Executes them using ActionService
    3. Handles scheduling and retries
    """

    def __init__(self):
        self.is_running = False
        self.poll_interval = 60  # seconds (Check every 1 minute)
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        """Start the action executor worker loop"""
        if self.is_running:
            logger.warning("ActionExecutorWorker already running")
            return

        self.is_running = True
        self._reset_stuck_actions()
        self._task = asyncio.create_task(self._run_loop())
        logger.info("⚙️ ActionExecutorWorker started - polling every %ds", self.poll_interval)

    def _reset_stuck_actions(self):
        """Reset actions stuck in EXECUTING status back to APPROVED"""
        db: Session = SessionLocal()
        try:
            stuck_count = db.query(AgentAction).filter(
                AgentAction.status == ActionStatus.EXECUTING
            ).update({"status": ActionStatus.APPROVED})
            db.commit()
            if stuck_count > 0:
                logger.info(f"♻️ Reset {stuck_count} stuck actions back to APPROVED")
        except Exception as e:
            logger.error(f"Failed to reset stuck actions: {e}")
            db.rollback()
        finally:
            db.close()

    async def stop(self):
        """Stop the action executor worker"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 ActionExecutorWorker stopped")

    async def _run_loop(self):
        """Main loop: periodically process actions"""
        while self.is_running:
            try:
                await self._process_actions()
            except Exception as e:
                logger.error(f"ActionExecutorWorker loop error: {e}")
            
            await asyncio.sleep(self.poll_interval)

    async def _process_actions(self):
        """Find and execute ready actions"""
        # 1. First find IDs of actions to execute
        db_read: Session = SessionLocal()
        try:
            # Get APPROVED actions
            ready_action_ids = [a.id for a in db_read.query(AgentAction.id).filter(
                AgentAction.status == ActionStatus.APPROVED
            ).all()]

            # Get SCHEDULED actions that are due
            now = datetime.utcnow()
            due_scheduled_ids = [a.id for a in db_read.query(AgentAction.id).filter(
                AgentAction.status == ActionStatus.SCHEDULED,
                AgentAction.scheduled_for <= now
            ).all()]

            all_ids = ready_action_ids + due_scheduled_ids

            if not all_ids:
                return

            logger.info(f"⚙️ ActionExecutor: Found {len(all_ids)} actions to execute")

            # 2. Execute each one in a separate session/transaction
            loop = asyncio.get_event_loop()
            for action_id in all_ids:
                if not self.is_running:
                    break
                    
                db_exec: Session = SessionLocal()
                try:
                    action_service = ActionService(db_exec)
                    logger.debug(f"  Executing action {action_id}")
                    # Use run_in_executor to avoid blocking the event loop with synchronous DB/Email work
                    await loop.run_in_executor(None, action_service.execute_action, action_id)
                except Exception as e:
                    logger.error(f"Failed to execute action {action_id}: {e}")
                finally:
                    db_exec.close()
                
                # Yield control back to the event loop after each action
                await asyncio.sleep(0.01)

        finally:
            db_read.close()


# Global singleton instance
action_executor_worker = ActionExecutorWorker()
