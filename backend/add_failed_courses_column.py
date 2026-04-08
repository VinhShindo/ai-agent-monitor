"""
Add failed_courses column to students table
"""

from app.database import engine
from sqlalchemy import text

def add_column():
    with engine.connect() as conn:
        try:
            conn.execute(text('ALTER TABLE students ADD COLUMN failed_courses TEXT'))
            conn.commit()
            print('✓ Added failed_courses column to students table')
        except Exception as e:
            if 'duplicate column name' in str(e).lower() or 'already exists' in str(e).lower():
                print('✓ Column failed_courses already exists')
            else:
                print(f'✗ Error: {e}')
                raise

if __name__ == '__main__':
    add_column()
