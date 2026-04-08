"""
Migration: Add enrollment status tracking fields for agentic workflow
Adds: approved_at, dropped_at, completed_at, enrolled_by, task_id, approval_required, notes
"""
from app.database import SessionLocal, engine
from sqlalchemy import text

def migrate():
    db = SessionLocal()
    
    try:
        print("🔄 Migrating enrollment tracking fields...")
        
        # Check existing columns (SQLite compatible)
        result = db.execute(text("PRAGMA table_info(enrollments)"))
        existing_columns = {row[1] for row in result}
        print(f"  📋 Existing columns: {existing_columns}")
        
        # Map of column -> SQL definition
        new_columns = {
            "approved_at": "ALTER TABLE enrollments ADD COLUMN approved_at TIMESTAMP",
            "dropped_at": "ALTER TABLE enrollments ADD COLUMN dropped_at TIMESTAMP",
            "completed_at": "ALTER TABLE enrollments ADD COLUMN completed_at TIMESTAMP",
            "enrolled_by": "ALTER TABLE enrollments ADD COLUMN enrolled_by VARCHAR(20) DEFAULT 'manual'",
            "task_id": "ALTER TABLE enrollments ADD COLUMN task_id INTEGER",
            "approval_required": "ALTER TABLE enrollments ADD COLUMN approval_required BOOLEAN DEFAULT 0",
            "notes": "ALTER TABLE enrollments ADD COLUMN notes TEXT",
        }
        
        added_count = 0
        for col_name, sql in new_columns.items():
            if col_name not in existing_columns:
                try:
                    db.execute(text(sql))
                    print(f"  ✅ Added column: {col_name}")
                    added_count += 1
                except Exception as e:
                    print(f"  ⚠️  Failed to add {col_name}: {e}")
            else:
                print(f"  ⏭️  Column {col_name} already exists, skipping")
        
        # Add index on status
        try:
            db.execute(text("CREATE INDEX IF NOT EXISTS idx_enrollments_status ON enrollments(status)"))
            print(f"  ✅ Created index on status")
        except Exception as e:
            print(f"  ⚠️  Index creation: {e}")
        
        db.commit()
        print(f"\n✅ Migration completed! Added {added_count} new columns.")
        
        # Show updated schema
        result = db.execute(text("PRAGMA table_info(enrollments)"))
        print("\n📊 Current schema:")
        for row in result:
            print(f"  - {row[1]}: {row[2]} (nullable: {row[3] == 0}, default: {row[4]})")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    migrate()
