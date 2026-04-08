
import asyncio
import logging
import sys
import os
from datetime import datetime, timedelta

# Update path to include parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.services.goal_service import GoalService
from app.services.action_service import ActionService
from app.services.memory_service import MemoryService
from app.models.student import Student
from app.models.goal import GoalType, GoalStatus
from app.models.agent_action import ActionType, ActionStatus, RiskLevel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def seed_agent_data():
    db = SessionLocal()
    try:
        # Get first student
        student = db.query(Student).first()
        if not student:
            logger.error("No student found. Please seed students first.")
            return

        logger.info(f"Seeding data for student: {student.student_code} (ID: {student.id})")
        user_id = student.user_id

        # 1. Seed Goals
        goal_service = GoalService(db)
        
        # Check if goals exist
        existing_goals = goal_service.get_user_goals(user_id)
        if not existing_goals:
            # Create GPA Goal
            goal_service.create_goal(
                user_id=user_id,
                student_id=student.id,
                title="Đạt GPA 3.6 kỳ này",
                description="Cải thiện điểm số các môn chuyên ngành",
                goal_type=GoalType.GPA_TARGET,
                target_value={"gpa": 3.6},
                deadline=datetime.now() + timedelta(days=90),
                priority=1
            )
            
            # Create Skill Goal
            goal_service.create_goal(
                user_id=user_id,
                student_id=student.id,
                title="Hoàn thành chứng chỉ IELTS 7.0",
                description="Chuẩn bị hồ sơ du học/tốt nghiệp",
                goal_type=GoalType.SKILL,
                target_value={"score": 7.0},
                deadline=datetime.now() + timedelta(days=120),
                priority=2
            )
            logger.info("Created 2 sample goals")
        else:
            logger.info(f"Student already has {len(existing_goals)} goals")

        # 2. Seed Pending Actions
        action_service = ActionService(db)
        existing_actions = action_service.get_pending_actions(user_id)
        
        if not existing_actions:
            # Create action to register courses
            action_service.create_action(
                user_id=user_id,
                # student_id parameter doesn't exist in create_action signature, use payload or target_entity_id
                target_entity_type="student",
                target_entity_id=student.id,
                title="Đăng ký môn học thay thế",
                description="Đăng ký môn 'Nhập môn AI' thay cho 'Hệ chuyên gia' do trùng lịch",
                action_type=ActionType.REGISTER_COURSE,
                payload={"course_code": "INT3401", "class_id": "INT3401_20"},
                impact_summary="Môn học bắt buộc để ra trường đúng hạn. Đã check không trùng lịch.",
                requires_approval=True
            )
            logger.info("Created sample pending action")
        
        # 3. Seed Memories
        memory_service = MemoryService(db)
        # Add some memories if services allows (might be implicit)
        # memory_service.add_memory(...) - simplistic implementation
        
        logger.info("Agent data seeding completed successfully!")
        
    except Exception as e:
        logger.error(f"Error seeding data: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_agent_data()
