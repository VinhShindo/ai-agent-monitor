"""
Migration script to add RAG fields to documents table
Run: python migrate_add_rag_fields.py
"""
from app.database import engine
from sqlalchemy import text

def migrate():
    with engine.connect() as conn:
        try:
            # Check if columns already exist
            result = conn.execute(text("PRAGMA table_info(documents)"))
            columns = [row[1] for row in result]
            
            if 'vector_indexed' not in columns:
                print("Adding vector_indexed column...")
                conn.execute(text(
                    "ALTER TABLE documents ADD COLUMN vector_indexed BOOLEAN DEFAULT 0"
                ))
                conn.commit()
                print("✓ Added vector_indexed column")
            else:
                print("✓ vector_indexed column already exists")
            
            if 'index_status' not in columns:
                print("Adding index_status column...")
                conn.execute(text(
                    "ALTER TABLE documents ADD COLUMN index_status VARCHAR(20) DEFAULT 'pending'"
                ))
                conn.commit()
                print("✓ Added index_status column")
            else:
                print("✓ index_status column already exists")
            
            print("\n✅ Migration completed successfully!")
            
        except Exception as e:
            print(f"❌ Migration failed: {e}")
            conn.rollback()
            raise

if __name__ == "__main__":
    migrate()
