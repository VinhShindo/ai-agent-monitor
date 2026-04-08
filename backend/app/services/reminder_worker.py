"""
Background worker for sending event reminders to Zalo groups
Runs periodically to check for upcoming events and send reminders
"""
import asyncio
import subprocess
import shutil
from datetime import datetime, timedelta
from typing import List
import logging
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.zalo_agent import ZaloEvent, ZaloReminder, ZaloGroup

logger = logging.getLogger(__name__)


class ReminderWorker:
    """Worker to send event reminders to Zalo groups"""
    
    def __init__(self):
        self.zalo_agent_path = shutil.which("zalo-agent")
        if not self.zalo_agent_path:
            logger.warning("zalo-agent CLI not found - reminders will not be sent to Zalo")
    
    def send_zalo_message(self, group_id: str, message: str) -> bool:
        """Send a message to Zalo group using CLI"""
        if not self.zalo_agent_path:
            logger.warning("Cannot send message - zalo-agent not available")
            return False
        
        try:
            cmd = [
                self.zalo_agent_path,
                "msg", "send",
                "-t", "1",  # Type 1 = group
                group_id,
                message
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=10,
                text=True,
                encoding='utf-8',
                errors='ignore'
            )
            
            if result.returncode == 0:
                logger.info(f"✅ Sent reminder to group {group_id}")
                return True
            else:
                logger.error(f"❌ Failed to send to group {group_id}: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending Zalo message: {e}")
            return False
    
    def format_reminder_message(self, event: ZaloEvent, minutes_until: int) -> str:
        """Format a nice reminder message"""
        
        # Event type emoji
        type_emoji = {
            'schedule': '📅',
            'deadline': '⏰',
            'exam': '📝',
            'meeting': '👥'
        }
        emoji = type_emoji.get(event.event_type, '📌')
        
        # Time description
        if minutes_until <= 0:
            time_desc = "ĐANG DIỄN RA"
        elif minutes_until < 60:
            time_desc = f"còn {minutes_until} phút nữa"
        elif minutes_until < 1440:
            hours = minutes_until // 60
            time_desc = f"còn {hours} giờ nữa"
        else:
            days = minutes_until // 1440
            time_desc = f"còn {days} ngày nữa"
        
        # Build message
        message = f"""{emoji} NHẮC NHỞ SỰ KIỆN

📌 {event.title}

🗓️ Ngày: {event.event_date.strftime('%d/%m/%Y')}"""
        
        if event.event_time:
            message += f"\n🕐 Giờ: {event.event_time}"
        
        message += f"\n⏱️ {time_desc.upper()}"
        
        if event.description:
            message += f"\n\n📝 Chi tiết:\n{event.description}"
        
        message += "\n\n⚠️ Đừng quên nhé!"
        
        return message
    
    def check_and_send_reminders(self, db: Session) -> int:
        """
        Check for events that need reminders and send them
        Returns number of reminders sent
        """
        now = datetime.now()
        sent_count = 0
        
        # Get all pending reminders
        reminders = db.query(ZaloReminder).filter(
            ZaloReminder.sent == False,
            ZaloReminder.remind_at <= now
        ).all()
        
        logger.info(f"Found {len(reminders)} pending reminders")
        
        for reminder in reminders:
            try:
                # Get event and group
                event = db.query(ZaloEvent).filter(ZaloEvent.id == reminder.event_id).first()
                group = db.query(ZaloGroup).filter(ZaloGroup.id == reminder.group_id).first()
                
                if not event or not group:
                    logger.warning(f"Event or group not found for reminder {reminder.id}")
                    reminder.sent = True
                    continue
                
                # Calculate minutes until event
                event_datetime = datetime.combine(event.event_date, datetime.min.time())
                if event.event_time:
                    try:
                        hour, minute = map(int, event.event_time.split(':'))
                        event_datetime = event_datetime.replace(hour=hour, minute=minute)
                    except:
                        pass
                
                minutes_until = int((event_datetime - now).total_seconds() / 60)
                
                # Format message
                message = self.format_reminder_message(event, minutes_until)
                
                # Send to Zalo
                success = self.send_zalo_message(group.zalo_group_id, message)
                
                # Mark as sent
                reminder.sent = True
                reminder.sent_at = now
                
                if success:
                    sent_count += 1
                    logger.info(f"✅ Sent reminder for event: {event.title}")
                
                db.commit()
                
            except Exception as e:
                logger.error(f"Error sending reminder {reminder.id}: {e}")
                db.rollback()
                continue
        
        return sent_count
    
    def create_reminders_for_events(self, db: Session) -> int:
        """
        Create reminder records for events that don't have them yet
        Returns number of reminders created
        """
        # Get events without reminders
        events = db.query(ZaloEvent).filter(
            ZaloEvent.event_date >= datetime.now().date()
        ).all()
        
        created_count = 0
        
        for event in events:
            # Check if reminder already exists
            existing = db.query(ZaloReminder).filter(
                ZaloReminder.event_id == event.id
            ).first()
            
            if existing:
                continue
            
            # Calculate reminder time
            event_datetime = datetime.combine(event.event_date, datetime.min.time())
            if event.event_time:
                try:
                    hour, minute = map(int, event.event_time.split(':'))
                    event_datetime = event_datetime.replace(hour=hour, minute=minute)
                except:
                    pass
            
            remind_at = event_datetime - timedelta(minutes=event.remind_before_minutes)
            
            # Don't create if reminder time has passed
            if remind_at < datetime.now():
                continue
            
            # Create reminder
            reminder = ZaloReminder(
                group_id=event.group_id,
                event_id=event.id,
                title=f"Nhắc nhở: {event.title}",
                remind_at=remind_at,
                message=self.format_reminder_message(event, event.remind_before_minutes),
                sent=False
            )
            
            db.add(reminder)
            created_count += 1
        
        db.commit()
        logger.info(f"Created {created_count} new reminders")
        return created_count
    
    async def run_once(self):
        """Run one iteration of the worker"""
        db = SessionLocal()
        try:
            logger.info("🔄 Running reminder worker...")
            
            # Create reminders for new events
            created = self.create_reminders_for_events(db)
            
            # Send pending reminders
            sent = self.check_and_send_reminders(db)
            
            logger.info(f"✅ Worker completed: {created} reminders created, {sent} sent")
            
        except Exception as e:
            logger.error(f"Error in reminder worker: {e}")
        finally:
            db.close()
    
    async def run_forever(self, interval_minutes: int = 5):
        """Run worker continuously"""
        logger.info(f"🚀 Starting reminder worker (interval: {interval_minutes} minutes)")
        
        while True:
            try:
                await self.run_once()
            except Exception as e:
                logger.error(f"Worker error: {e}")
            
            # Wait before next iteration
            await asyncio.sleep(interval_minutes * 60)


# Global instance
reminder_worker = ReminderWorker()
