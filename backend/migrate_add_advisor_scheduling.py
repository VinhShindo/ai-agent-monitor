#!/usr/bin/env python3
"""
Migration: Add Advisor Scheduling Tables
Creates tables for meeting booking and scheduling
"""

import sys
sys.path.insert(0, '/hdd3/speech_project/vietlv/datn/FullDATN/backend')

from sqlalchemy import create_engine, text
from app.config import settings
from app.database import get_db

def migrate():
    """Add advisor scheduling tables"""
    print("🔄 Migrating advisor scheduling tables...")
    
    db = next(get_db())
    
    try:
        # 1. Create advisor_schedules table
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS advisor_schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lecturer_id INTEGER NOT NULL,
                day_of_week INTEGER NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                slot_duration INTEGER DEFAULT 30,
                buffer_time INTEGER DEFAULT 5,
                max_bookings_per_slot INTEGER DEFAULT 1,
                location VARCHAR(200),
                meeting_mode VARCHAR(20) DEFAULT 'in_person',
                effective_from DATETIME DEFAULT CURRENT_TIMESTAMP,
                effective_until DATETIME,
                is_active BOOLEAN DEFAULT TRUE,
                FOREIGN KEY (lecturer_id) REFERENCES lecturers(id)
            )
        """))
        print("   ✅ Created advisor_schedules table")
        
        # 2. Create meeting_slots table
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS meeting_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_id INTEGER,
                lecturer_id INTEGER NOT NULL,
                date DATETIME NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                status VARCHAR(20) DEFAULT 'available',
                booked_by INTEGER,
                booked_at DATETIME,
                meeting_mode VARCHAR(20) DEFAULT 'in_person',
                location VARCHAR(200),
                meeting_link VARCHAR(500),
                notes TEXT,
                FOREIGN KEY (schedule_id) REFERENCES advisor_schedules(id),
                FOREIGN KEY (lecturer_id) REFERENCES lecturers(id),
                FOREIGN KEY (booked_by) REFERENCES students(id)
            )
        """))
        print("   ✅ Created meeting_slots table")
        
        # 3. Create advising_meetings table
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS advising_meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_id INTEGER UNIQUE NOT NULL,
                student_id INTEGER NOT NULL,
                lecturer_id INTEGER NOT NULL,
                status VARCHAR(20) DEFAULT 'scheduled',
                meeting_type VARCHAR(50),
                topic VARCHAR(300),
                student_notes TEXT,
                student_confirmed BOOLEAN DEFAULT FALSE,
                advisor_confirmed BOOLEAN DEFAULT FALSE,
                reminder_sent_at DATETIME,
                reminder_count INTEGER DEFAULT 0,
                student_attended BOOLEAN,
                check_in_time DATETIME,
                check_out_time DATETIME,
                actual_duration INTEGER,
                advisor_notes TEXT,
                action_items TEXT,
                follow_up_required BOOLEAN DEFAULT FALSE,
                follow_up_date DATETIME,
                student_rating INTEGER,
                student_feedback TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (slot_id) REFERENCES meeting_slots(id),
                FOREIGN KEY (student_id) REFERENCES students(id),
                FOREIGN KEY (lecturer_id) REFERENCES lecturers(id)
            )
        """))
        print("   ✅ Created advising_meetings table")
        
        # 4. Create indexes
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_schedules_lecturer ON advisor_schedules(lecturer_id)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_slots_date ON meeting_slots(date)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_slots_status ON meeting_slots(status)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_slots_lecturer ON meeting_slots(lecturer_id)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_meetings_status ON advising_meetings(status)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_meetings_student ON advising_meetings(student_id)"))
        print("   ✅ Created indexes")
        
        db.commit()
        print("\n✅ Migration completed successfully!")
        print(f"   📦 3 new tables: advisor_schedules, meeting_slots, advising_meetings")
        print(f"   🔍 6 indexes created for performance")
        
        return True
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)
