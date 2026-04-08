"""
Run the reminder worker as a background service
This will continuously check for pending reminders and send them
"""
import asyncio
import logging
from app.services.reminder_worker import reminder_worker

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

async def main():
    """Main entry point"""
    logger.info("🚀 Starting Zalo Reminder Worker...")
    logger.info("📌 This worker will:")
    logger.info("   - Check for upcoming events every 5 minutes")
    logger.info("   - Create reminders for new events")
    logger.info("   - Send reminder messages to Zalo groups")
    logger.info("")
    
    try:
        await reminder_worker.run_forever(interval_minutes=5)
    except KeyboardInterrupt:
        logger.info("\n👋 Stopping worker...")
    except Exception as e:
        logger.error(f"❌ Worker crashed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
