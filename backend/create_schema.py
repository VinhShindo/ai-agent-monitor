"""
create_schema.py - Tạo schema database thuần túy cho production

Script này CHỈ tạo các tables từ models, KHÔNG seed dữ liệu giả.
Dùng khi bạn đã có dữ liệu thật và chỉ cần khởi tạo database structure.

Usage:
    python create_schema.py          # Tạo tables mới (giữ nguyên data cũ nếu có)
    python create_schema.py --reset  # XÓA HẾT và tạo lại từ đầu (NGUY HIỂM!)

Note: Script này import tất cả models để SQLAlchemy biết cần tạo table gì
"""

import argparse
import sys

from app.database import engine, Base

# Import ALL models để Base.metadata biết tất cả tables cần tạo
from app.models.user import User, Role
from app.models.academic import (
    Cohort, Major, CohortMajor, Course, CoursePrerequisite,
    Curriculum, Term, ClassAdmin, CourseSection
)
from app.models.student import Student, Enrollment, Grade, Attendance, StudentAIPlan
from app.models.lecturer import Lecturer
from app.models.finance import StudentFinanceSummary, FinanceTransaction
from app.models.document import Document, DocumentTag
from app.models.advising import AdvisingSession, Notification
from app.models.advising_schedule import AdvisorSchedule, MeetingSlot, AdvisingMeeting
from app.models.conversation import ConversationSession, ConversationMessage, UserMemory, EpisodicMemory
from app.models.agent_action import AgentAction
from app.models.agent_memory import AgentMemory
from app.models.agent_plan import AgentPlan
from app.models.social_chat import ChatGroup, ChatGroupMember, ChatMessage, MessageReaction, ChatPoll, ChatInvitation
from app.models.team import Team, TeamMember, TeamActivity
from app.models.task import Task
from app.models.approval import ApprovalRequest
from app.models.audit_log import AuditLog
from app.models.automation_rule import AutomationRule, RuleLog
from app.models.goal import Goal
from app.models.evidence import EvidenceRecord
from app.models.ai_config import AIConfig


def create_schema_only(reset: bool = False):
    """
    Tạo schema database từ models
    
    Args:
        reset: Nếu True, XÓA HẾT tables cũ trước khi tạo mới (CẢNH BÁO: MẤT DỮ LIỆU!)
    """
    if reset:
        confirm = input("⚠️  CẢNH BÁO: Bạn sắp XÓA HẾT dữ liệu trong database!\n"
                       "Gõ 'YES' (viết hoa) để xác nhận: ")
        if confirm != "YES":
            print("❌ Đã hủy. Không có gì bị xóa.")
            return
        
        print("🗑️  Đang xóa tất cả tables...")
        Base.metadata.drop_all(bind=engine)
        print("✅ Đã xóa xong")
    
    print("🔨 Đang tạo schema database...")
    Base.metadata.create_all(bind=engine)
    print("✅ Đã tạo xong tất cả tables!")
    
    # List các tables đã tạo
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    print(f"\n📊 Tổng cộng: {len(tables)} tables")
    print("=" * 60)
    for table in sorted(tables):
        print(f"  • {table}")
    print("=" * 60)
    print("\n✅ Database schema đã sẵn sàng! Giờ bạn có thể import dữ liệu thật.")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Tạo database schema từ models (không seed dữ liệu giả)"
    )
    parser.add_argument(
        "--reset", 
        action="store_true",
        help="XÓA HẾT tables cũ và tạo lại từ đầu (NGUY HIỂM - MẤT DỮ LIỆU!)"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    
    try:
        create_schema_only(reset=args.reset)
    except Exception as e:
        print(f"\n❌ LỖI: {e}", file=sys.stderr)
        sys.exit(1)
