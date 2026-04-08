"""
Add zalo_phone column to users table and set default value
"""

from sqlalchemy import text
from app.database import engine

def add_zalo_phone_column():
    """Add zalo_phone column to users table"""
    
    with engine.connect() as conn:
        # Check if column exists
        result = conn.execute(text("PRAGMA table_info(users)"))
        columns = [row[1] for row in result]
        
        if 'zalo_phone' not in columns:
            print("Adding zalo_phone column...")
            conn.execute(text("ALTER TABLE users ADD COLUMN zalo_phone VARCHAR(20) DEFAULT '0123456789'"))
            conn.commit()
            print("✓ Added zalo_phone column")
            
            # Update existing users
            conn.execute(text("UPDATE users SET zalo_phone = '0123456789' WHERE zalo_phone IS NULL"))
            conn.commit()
            print("✓ Set default zalo_phone for all existing users")
        else:
            print("✓ zalo_phone column already exists")
            
            # Make sure all users have a value
            result = conn.execute(text("SELECT COUNT(*) FROM users WHERE zalo_phone IS NULL"))
            null_count = result.fetchone()[0]
            
            if null_count > 0:
                print(f"Updating {null_count} users with NULL zalo_phone...")
                conn.execute(text("UPDATE users SET zalo_phone = '0123456789' WHERE zalo_phone IS NULL"))
                conn.commit()
                print("✓ Updated NULL values")

if __name__ == '__main__':
    add_zalo_phone_column()
