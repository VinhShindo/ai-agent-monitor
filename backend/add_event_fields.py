"""
Add new fields to zalo_events table
"""
from sqlalchemy import text
from app.database import engine

def add_event_fields():
    with engine.connect() as conn:
        # Add remind_before_minutes column
        try:
            conn.execute(text("""
                ALTER TABLE zalo_events 
                ADD COLUMN remind_before_minutes INTEGER DEFAULT 60
            """))
            conn.commit()
            print("✅ Added remind_before_minutes column")
        except Exception as e:
            print(f"⚠️ remind_before_minutes column might already exist: {e}")
        
        # Add recurrence column
        try:
            conn.execute(text("""
                ALTER TABLE zalo_events 
                ADD COLUMN recurrence VARCHAR(20) DEFAULT 'once'
            """))
            conn.commit()
            print("✅ Added recurrence column")
        except Exception as e:
            print(f"⚠️ recurrence column might already exist: {e}")

if __name__ == "__main__":
    add_event_fields()
    print("\n✅ Migration completed!")
