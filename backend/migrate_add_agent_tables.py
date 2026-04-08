"""
Database Migration Script
Adds Task and ApprovalRequest tables to support AI Agent system
Run this after backing up the database
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import create_engine, text
from app.database import Base, engine
from app.config import settings
from app.models import Task, ApprovalRequest
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def migrate_add_agent_tables():
    """
    Add Task and ApprovalRequest tables to database
    """
    logger.info("Starting migration: Adding Agent System tables")
    
    try:
        # Use the existing engine from app.database
        logger.info("Creating Task table...")
        Task.__table__.create(engine, checkfirst=True)
        
        logger.info("Creating ApprovalRequest table...")
        ApprovalRequest.__table__.create(engine, checkfirst=True)
        
        logger.info("✓ Migration completed successfully!")
        logger.info("New tables created:")
        logger.info("  - tasks")
        logger.info("  - approval_requests")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Migration failed: {e}")
        return False


if __name__ == "__main__":
    print("=" * 70)
    print("DATABASE MIGRATION: Add AI Agent Tables")
    print("=" * 70)
    print()
    print("This will add the following tables:")
    print("  1. tasks - Task management with state machine")
    print("  2. approval_requests - Human-in-the-loop approval system")
    print()
    
    response = input("Proceed with migration? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        success = migrate_add_agent_tables()
        if success:
            print("\n✓ Migration completed! Agent system tables are ready.")
        else:
            print("\n✗ Migration failed. Check logs above.")
            sys.exit(1)
    else:
        print("Migration cancelled.")
        sys.exit(0)
