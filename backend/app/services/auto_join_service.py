"""
Auto-join users to appropriate groups based on their role and profile
"""
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.student import Student
from app.models.social_chat import ChatGroup, ChatGroupMember, MemberRole, GroupType
from typing import List
import logging
import traceback

logger = logging.getLogger(__name__)

def auto_join_user_to_groups(db: Session, user: User) -> List[ChatGroup]:
    """
    Automatically join user to appropriate groups based on their role and profile
    
    For students:
    - Join "DNU General" (university-wide)
    - Join their cohort group (e.g., K15, K16)
    - Join class group if exists
    
    For lecturers:
    - Join "DNU General"
    - Join department/faculty groups if exists
    
    For staff/admin:
    - Join "DNU General"
    - Join "Announcements"
    
    Returns list of groups user was added to
    """
    joined_groups = []
    
    try:
        # Get groups user is already member of
        existing_memberships = db.query(ChatGroupMember).filter(
            ChatGroupMember.user_id == user.id
        ).all()
        existing_group_ids = {m.group_id for m in existing_memberships}
        
        # 1. Join DNU General (everyone)
        dnu_general = db.query(ChatGroup).filter(
            ChatGroup.slug == 'dnu-general'
        ).first()
        
        if dnu_general and dnu_general.id not in existing_group_ids:
            _join_group(db, user, dnu_general, MemberRole.MEMBER)
            joined_groups.append(dnu_general)
            logger.info(f"User {user.id} joined DNU General")
        
        # 2. Student-specific groups
        user_role = user.role.name if hasattr(user.role, 'name') else str(user.role)
        logger.info(f"User {user.id} has role: {user_role}")
        
        if user_role == 'student':
            logger.info(f"Processing student-specific groups for user {user.id}")
            student = db.query(Student).filter(Student.user_id == user.id).first()
            
            if student and student.cohort_id:
                # Join cohort group (e.g., K15 Community, K16 Tech Hub)
                cohort_groups = db.query(ChatGroup).filter(
                    ChatGroup.group_type == GroupType.COHORT,
                    ChatGroup.cohort_id == student.cohort_id,
                    ChatGroup.is_active == True
                ).all()
                
                logger.info(f"Found {len(cohort_groups)} cohort groups for student {user.id} with cohort_id={student.cohort_id}")
            else:
                logger.warning(f"Student {user.id} has no cohort_id or no student record")
                cohort_groups = []
                
            for group in cohort_groups:
                if group.id not in existing_group_ids:
                    _join_group(db, user, group, MemberRole.MEMBER)
                    joined_groups.append(group)
                    logger.info(f"Student {user.id} joined cohort group {group.name}")
            
            # Join Student Support group
            student_support = db.query(ChatGroup).filter(
                ChatGroup.slug == 'student-support'
            ).first()
            
            if student_support and student_support.id not in existing_group_ids:
                _join_group(db, user, student_support, MemberRole.MEMBER)
                joined_groups.append(student_support)
                logger.info(f"Student {user.id} joined Student Support")
        
        # 3. Staff/Admin join Announcements
        if user_role in ['staff', 'admin']:
            logger.info(f"Processing staff/admin groups for user {user.id}")
            announcements = db.query(ChatGroup).filter(
                ChatGroup.slug == 'announcements'
            ).first()
            
            if announcements and announcements.id not in existing_group_ids:
                role = MemberRole.ADMIN if user_role == 'admin' else MemberRole.MODERATOR
                _join_group(db, user, announcements, role)
                joined_groups.append(announcements)
                logger.info(f"{user_role.capitalize()} {user.id} joined Announcements")
        
        db.commit()
        logger.info(f"User {user.id} successfully joined {len(joined_groups)} groups")
        return joined_groups
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error auto-joining user {user.id}: {e}")
        logger.error(traceback.format_exc())
        # Return empty but don't crash
        return []


def _join_group(db: Session, user: User, group: ChatGroup, role: MemberRole = MemberRole.MEMBER):
    """Helper function to join a user to a group"""
    membership = ChatGroupMember(
        group_id=group.id,
        user_id=user.id,
        role=role,
        unread_count=0,
        mention_count=0,
        message_count=0,
        can_post=True,
        can_delete_messages=False,
        can_ban_members=False,
        can_invite=True if role in [MemberRole.ADMIN, MemberRole.MODERATOR] else False
    )
    db.add(membership)
    
    # Increment member count
    group.member_count += 1
    db.flush()


def ensure_default_groups_exist(db: Session):
    """
    Ensure default groups exist in database
    Called during app startup or first-time setup
    """
    from app.models.social_chat import GroupVisibility
    
    default_groups = [
        {
            'name': 'DNU General',
            'slug': 'dnu-general',
            'description': 'Kênh thảo luận chung toàn trường',
            'group_type': GroupType.UNIVERSITY,
            'visibility': GroupVisibility.PUBLIC,
            'enable_ai_bot': True,
            'member_count': 0,
            'message_count': 0,
        },
        {
            'name': 'Student Support',
            'slug': 'student-support',
            'description': 'Hỗ trợ và tư vấn cho sinh viên',
            'group_type': GroupType.UNIVERSITY,
            'visibility': GroupVisibility.PUBLIC,
            'enable_ai_bot': True,
            'member_count': 0,
            'message_count': 0,
        },
        {
            'name': 'Announcements',
            'slug': 'announcements',
            'description': 'Thông báo chính thức từ nhà trường',
            'group_type': GroupType.UNIVERSITY,
            'visibility': GroupVisibility.PUBLIC,
            'require_approval': True,
            'enable_ai_bot': False,
            'member_count': 0,
            'message_count': 0,
        },
    ]
    
    for group_data in default_groups:
        existing = db.query(ChatGroup).filter(
            ChatGroup.slug == group_data['slug']
        ).first()
        
        if not existing:
            group = ChatGroup(**group_data)
            db.add(group)
            logger.info(f"Created default group: {group_data['name']}")
    
    db.commit()
