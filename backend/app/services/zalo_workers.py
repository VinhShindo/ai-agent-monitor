import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.zalo_agent import ZaloGroup, ZaloReminder, ZaloMessage
from app.services.zalo_group_service import zalo_group_service
from app.services.zalo_oa_service import zalo_oa_service

logger = logging.getLogger(__name__)


class ZaloReminderWorker:
    """
    Background worker for sending Zalo reminders
    Checks for pending reminders and sends them
    """
    
    def __init__(self):
        self.name = "ZaloReminderWorker"
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._check_interval = 60  # Check every 60 seconds
    
    async def start(self):
        """Start the worker"""
        self._running = True
        self._task = asyncio.create_task(self._run())
        logger.info(f"✅ {self.name} started")
    
    async def stop(self):
        """Stop the worker"""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info(f"✅ {self.name} stopped")
    
    async def _run(self):
        """Main worker loop"""
        while self._running:
            try:
                await self._check_and_send_reminders()
            except Exception as e:
                logger.error(f"Error in {self.name}: {e}")
            
            await asyncio.sleep(self._check_interval)
    
    async def _check_and_send_reminders(self):
        """Check pending reminders and send them"""
        db = SessionLocal()
        try:
            now = datetime.utcnow()
            
            # Get pending reminders that are due
            pending_reminders = db.query(ZaloReminder).filter(
                ZaloReminder.sent == False,
                ZaloReminder.remind_at <= now
            ).limit(50).all()
            
            if not pending_reminders:
                return
            
            logger.info(f"Found {len(pending_reminders)} pending reminders")
            
            for reminder in pending_reminders:
                try:
                    await self._send_reminder(db, reminder)
                except Exception as e:
                    logger.error(f"Error sending reminder {reminder.id}: {e}")
            
        finally:
            db.close()
    
    async def _send_reminder(self, db: Session, reminder: ZaloReminder):
        """Send a single reminder"""
        group = db.query(ZaloGroup).filter(ZaloGroup.id == reminder.group_id).first()
        
        if not group or not group.is_active:
            reminder.sent = True
            reminder.sent_at = datetime.utcnow()
            db.commit()
            logger.warning(f"Group {reminder.group_id} not active, marking reminder as sent")
            return
        
        # Build message
        event_date_str = ""
        if reminder.event and reminder.event.event_date:
            event_date_str = reminder.event.event_date.strftime("%d/%m/%Y")
        
        message = reminder.message or f"""
⏰ Nhắc nhở!

{event_date_str}
        """
        
        # For demo: Store message in DB instead of sending via Zalo API
        zalo_group_service.store_message(
            db=db,
            group_id=reminder.group_id,
            sender_zalo_id="system",
            sender_name="Reminder Bot",
            content=message
        )
        
        # Mark as sent
        reminder.sent = True
        reminder.sent_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"✅ Sent reminder for event '{reminder.title}' to group {reminder.group_id}")


class ZaloEventExtractorWorker:
    """
    Background worker for extracting events from group messages
    Periodically scans recent messages for event/deadline info
    """
    
    def __init__(self):
        self.name = "ZaloEventExtractorWorker"
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._check_interval = 300  # Check every 5 minutes
    
    async def start(self):
        """Start the worker"""
        self._running = True
        self._task = asyncio.create_task(self._run())
        logger.info(f"✅ {self.name} started")
    
    async def stop(self):
        """Stop the worker"""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info(f"✅ {self.name} stopped")
    
    async def _run(self):
        """Main worker loop"""
        while self._running:
            try:
                await self._extract_events_from_messages()
            except Exception as e:
                logger.error(f"Error in {self.name}: {e}")
            
            await asyncio.sleep(self._check_interval)
    
    async def _extract_events_from_messages(self):
        """Extract events from recent messages"""
        db = SessionLocal()
        try:
            # Get active groups
            active_groups = db.query(ZaloGroup).filter(
                ZaloGroup.is_active == True
            ).all()
            
            for group in active_groups:
                # Get recent messages (last 24 hours) that haven't been processed
                from datetime import timedelta
                recent_cutoff = datetime.utcnow() - timedelta(hours=24)
                
                recent_messages = db.query(ZaloMessage).filter(
                    ZaloMessage.group_id == group.id,
                    ZaloMessage.created_at >= recent_cutoff,
                    ZaloMessage.extracted_events == None
                ).limit(20).all()
                
                for msg in recent_messages:
                    if self._might_contain_schedule(msg.content):
                        logger.info(f"Found potential schedule in message {msg.id}")
                        # Mark for extraction (in real implementation, call AI service)
                        # For now, just mark as processed
                        msg.extracted_events = []
                        db.commit()
            
        finally:
            db.close()
    
    def _might_contain_schedule(self, content: str) -> bool:
        """Check if message might contain schedule/event info"""
        keywords = [
            "lịch", "lich", "deadline", "hạn", "han", "thi", "exam",
            "nộp", "nop", "submit", "tuần", "tuan", "ngày", "ngay",
            "thứ", "thu", "phòng", "phong", "tiết", "tiet"
        ]
        content_lower = content.lower()
        return any(kw in content_lower for kw in keywords)


# Global instances
zalo_reminder_worker = ZaloReminderWorker()
zalo_event_extractor_worker = ZaloEventExtractorWorker()