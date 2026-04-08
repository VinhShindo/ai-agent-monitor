from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Sequence

from sqlalchemy.orm import Session

from app.models.conversation import ConversationSession, ConversationMessage
from app.services.text_utils import estimate_token_count

logger = logging.getLogger(__name__)

TAIL_MESSAGE_LIMIT = 20
TOKEN_BUDGET = 3500


@dataclass
class ConversationContext:
    """Context prepared for LLM including summary and recent history"""
    summary: Optional[str]
    summary_tokens: int
    history: List[dict]
    was_compacted: bool = False  # Flag to indicate if compaction occurred


class ConversationService:
    """
    Manage persistent chat sessions and runtime context preparation.
    """

    def __init__(self):
        self.tail_limit = TAIL_MESSAGE_LIMIT
        self.token_budget = TOKEN_BUDGET

    def get_or_create_session(
        self,
        db: Session,
        *,
        user_id: int,
        role: str,
        student_id: Optional[int] = None,
        lecturer_id: Optional[int] = None,
        advising_session_id: Optional[int] = None,
        title: Optional[str] = None,
        session_id: Optional[int] = None,  # NEW: explicit session_id
    ) -> ConversationSession:
        """Get specific session or create new one
        
        If session_id is provided, use that session.
        Otherwise, create a new session.
        """
        try:
            # If session_id provided, get that specific session
            if session_id:
                session_obj = self.get_session_for_user(db, session_id, user_id)
                if session_obj:
                    return session_obj
                logger.warning(f"Session {session_id} not found for user {user_id}, creating new")
            
            # Create new session
            return self.create_session(
                db,
                user_id=user_id,
                role=role,
                student_id=student_id,
                lecturer_id=lecturer_id,
                advising_session_id=advising_session_id,
                title=title or "AI Advisor",
            )
        except Exception as e:
            logger.error(f"Error in get_or_create_session: {e}")
            # Create new session as fallback
            return self.create_session(
                db,
                user_id=user_id,
                role=role,
                student_id=student_id,
                lecturer_id=lecturer_id,
                advising_session_id=advising_session_id,
                title=title or "AI Advisor",
            )

    def create_session(
        self,
        db: Session,
        *,
        user_id: int,
        role: str,
        student_id: Optional[int] = None,
        lecturer_id: Optional[int] = None,
        advising_session_id: Optional[int] = None,
        title: Optional[str] = None,
    ) -> ConversationSession:
        session_obj = ConversationSession(
            user_id=user_id,
            role=role,
            student_id=student_id,
            lecturer_id=lecturer_id,
            advising_session_id=advising_session_id,
            title=title or "Cuộc trò chuyện mới",
            summary=None,
            summary_token_count=0,
            last_activity_at=datetime.utcnow(),
        )
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        return session_obj

    def get_session_for_user(
        self, db: Session, session_id: int, user_id: int
    ) -> Optional[ConversationSession]:
        return (
            db.query(ConversationSession)
            .filter(
                ConversationSession.id == session_id,
                ConversationSession.user_id == user_id,
            )
            .first()
        )

    def get_latest_session(
        self, db: Session, user_id: int, role: str
    ) -> Optional[ConversationSession]:
        return (
            db.query(ConversationSession)
            .filter(
                ConversationSession.user_id == user_id,
                ConversationSession.role == role,
            )
            .order_by(ConversationSession.last_activity_at.desc().nullslast())
            .first()
        )

    def list_sessions(
        self, db: Session, user_id: int, role: str, limit: int = 20
    ) -> List[ConversationSession]:
        return (
            db.query(ConversationSession)
            .filter(
                ConversationSession.user_id == user_id,
                ConversationSession.role == role,
            )
            .order_by(ConversationSession.last_activity_at.desc().nullslast())
            .limit(limit)
            .all()
        )

    def get_last_message(
        self, db: Session, conversation: ConversationSession
    ) -> Optional[ConversationMessage]:
        return (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conversation.id)
            .order_by(ConversationMessage.created_at.desc())
            .first()
        )

    def append_message(
        self,
        db: Session,
        conversation: ConversationSession,
        *,
        role: str,
        content: str,
        agent_type: Optional[str] = None,
        agent_name: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> ConversationMessage:
        token_count = estimate_token_count(content)
        if role == "user" and not conversation.title:
            conversation.title = content[:80]
        message = ConversationMessage(
            conversation_id=conversation.id,
            role=role,
            content=content,
            agent_type=agent_type,
            agent_name=agent_name,
            message_metadata=metadata,
            token_count=token_count,
        )
        db.add(message)
        # Flush first so created_at is populated, then update activity ordering reliably.
        db.flush()
        conversation.last_activity_at = message.created_at or datetime.utcnow()
        db.commit()
        db.refresh(message)
        return message

    def rename_session(
        self,
        db: Session,
        conversation: ConversationSession,
        title: str
    ) -> ConversationSession:
        conversation.title = title.strip() or conversation.title
        db.commit()
        db.refresh(conversation)
        return conversation

    def _list_messages(self, db: Session, conversation: ConversationSession) -> List[ConversationMessage]:
        return (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conversation.id)
            .order_by(ConversationMessage.created_at.asc())
            .all()
        )

    async def prepare_context(
        self,
        db: Session,
        conversation: ConversationSession,
        *,
        summary_service,
    ) -> ConversationContext:
        """Prepare context for LLM with automatic compaction if needed"""
        try:
            messages = self._list_messages(db, conversation)
            messages, was_compacted = await self._maybe_compact_history(
                db, conversation, messages, summary_service
            )
            active_messages = [m for m in messages if not m.is_compacted]
            tail = active_messages[-self.tail_limit:]
            
            history = [
                {
                    "role": m.role,
                    "content": m.content,
                    "agent": m.agent_type,
                    "agent_name": m.agent_name,
                    "created_at": m.created_at.isoformat(),
                }
                for m in tail
            ]
            
            summary_text = conversation.summary or ""
            summary_tokens = conversation.summary_token_count or estimate_token_count(summary_text)
            
            return ConversationContext(
                summary=summary_text,
                summary_tokens=summary_tokens,
                history=history,
                was_compacted=was_compacted
            )
        except Exception as e:
            logger.error(f"Error preparing context: {e}")
            return ConversationContext(
                summary=None,
                summary_tokens=0,
                history=[],
                was_compacted=False
            )

    async def _maybe_compact_history(
        self,
        db: Session,
        conversation: ConversationSession,
        messages: Sequence[ConversationMessage],
        summary_service,
    ) -> tuple[List[ConversationMessage], bool]:
        """Compact old messages into summary if token budget exceeded
        
        Returns:
            Tuple of (messages, was_compacted)
        """
        summary_tokens = conversation.summary_token_count or estimate_token_count(conversation.summary or "")
        active_messages = [m for m in messages if not m.is_compacted]
        active_tokens = sum(m.token_count or estimate_token_count(m.content) for m in active_messages)

        if summary_tokens + active_tokens <= self.token_budget:
            return list(messages), False

        if len(active_messages) <= self.tail_limit:
            return list(messages), False

        head = active_messages[:-self.tail_limit]
        if not head:
            return list(messages), False

        try:
            logger.info(f"Compacting {len(head)} messages for conversation {conversation.id}")
            summary_result = await summary_service.summarize(conversation.summary, head)
            conversation.summary = summary_result.text
            conversation.summary_token_count = summary_result.tokens
            
            for message in head:
                message.is_compacted = True
            
            db.commit()
            return self._list_messages(db, conversation), True
            
        except Exception as e:
            logger.error(f"Error during compaction: {e}")
            return list(messages), False

    def export_history(self, db: Session, conversation: ConversationSession, limit: int = 50) -> List[dict]:
        messages = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conversation.id)
            .order_by(ConversationMessage.created_at.desc())
            .limit(limit)
            .all()
        )
        export = [
            {
                "role": message.role,
                "content": message.content,
                "agent": message.agent_type,
                "agent_name": message.agent_name,
                "created_at": message.created_at.isoformat(),
            }
            for message in reversed(messages)
        ]
        return export

    def history_as_json(self, db: Session, conversation: ConversationSession, limit: int = 50) -> str:
        data = self.export_history(db, conversation, limit)
        return json.dumps(data, ensure_ascii=False)


conversation_service = ConversationService()
