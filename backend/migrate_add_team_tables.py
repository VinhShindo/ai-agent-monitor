#!/usr/bin/env python3
"""
Migration: Add Team Management Tables
Creates tables for team-based project courses
"""

import sys
sys.path.insert(0, '/hdd3/speech_project/vietlv/datn/FullDATN/backend')

from sqlalchemy import create_engine, text
from app.config import settings
from app.database import get_db

def migrate():
    """Add team management tables"""
    print("🔄 Migrating team management tables...")
    
    db = next(get_db())
    
    try:
        # 1. Create teams table
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(200) NOT NULL,
                section_id INTEGER NOT NULL,
                description TEXT,
                status VARCHAR(20) DEFAULT 'forming',
                project_title VARCHAR(300),
                project_description TEXT,
                github_repo VARCHAR(500),
                project_url VARCHAR(500),
                min_members INTEGER DEFAULT 3,
                max_members INTEGER DEFAULT 5,
                formed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                project_start_date DATETIME,
                project_deadline DATETIME,
                completed_at DATETIME,
                final_score FLOAT,
                instructor_notes TEXT,
                formation_criteria TEXT,
                formed_by VARCHAR(20) DEFAULT 'manual',
                FOREIGN KEY (section_id) REFERENCES course_sections(id)
            )
        """))
        print("   ✅ Created teams table")
        
        # 2. Create team_members table
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS team_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                role VARCHAR(20) DEFAULT 'member',
                joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                left_at DATETIME,
                contribution_score FLOAT,
                contribution_level VARCHAR(20),
                tasks_assigned INTEGER DEFAULT 0,
                tasks_completed INTEGER DEFAULT 0,
                commits_count INTEGER DEFAULT 0,
                code_lines_added INTEGER DEFAULT 0,
                meetings_attended INTEGER DEFAULT 0,
                meetings_total INTEGER DEFAULT 0,
                peer_ratings TEXT,
                strengths TEXT,
                areas_for_improvement TEXT,
                individual_score FLOAT,
                FOREIGN KEY (team_id) REFERENCES teams(id),
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """))
        print("   ✅ Created team_members table")
        
        # 3. Create team_activities table
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS team_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER NOT NULL,
                activity_type VARCHAR(50),
                title VARCHAR(300),
                description TEXT,
                scheduled_at DATETIME,
                completed_at DATETIME,
                attendees TEXT,
                submission_url VARCHAR(500),
                submission_notes TEXT,
                instructor_feedback TEXT,
                score FLOAT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(50),
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        """))
        print("   ✅ Created team_activities table")
        
        # 4. Create indexes
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_teams_section ON teams(section_id)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_teams_status ON teams(status)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_team_members_team ON team_members(team_id)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_team_members_student ON team_members(student_id)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_team_activities_team ON team_activities(team_id)"))
        print("   ✅ Created indexes")
        
        db.commit()
        print("\n✅ Migration completed successfully!")
        print(f"   📦 3 new tables: teams, team_members, team_activities")
        print(f"   🔍 5 indexes created for performance")
        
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
