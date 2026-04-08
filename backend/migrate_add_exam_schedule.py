"""Migration: Add exam schedule fields to course_sections table"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import engine
from sqlalchemy import text

def migrate():
    with engine.connect() as conn:
        cols = [
            "ALTER TABLE course_sections ADD COLUMN midterm_exam_date DATE",
            "ALTER TABLE course_sections ADD COLUMN midterm_exam_time VARCHAR(20)",
            "ALTER TABLE course_sections ADD COLUMN midterm_exam_room VARCHAR(50)",
            "ALTER TABLE course_sections ADD COLUMN final_exam_date DATE",
            "ALTER TABLE course_sections ADD COLUMN final_exam_time VARCHAR(20)",
            "ALTER TABLE course_sections ADD COLUMN final_exam_room VARCHAR(50)",
        ]
        for sql in cols:
            try:
                conn.execute(text(sql))
                print(f"OK: {sql}")
            except Exception as e:
                print(f"SKIP (already exists?): {e}")
        conn.commit()
    print("Migration done.")

if __name__ == "__main__":
    migrate()
