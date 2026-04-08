"""
Migration script to create conversation/memory tables and backfill chat history.
Run: python migrate_conversation_memory.py
"""
import json
from typing import List

from sqlalchemy import text

from app.database import engine, SessionLocal
from app.models import (
    AdvisingSession,
    Student,
    ConversationSession,
    ConversationMessage,
    UserMemory,
    EpisodicMemory,
)


def ensure_tables():
    ConversationSession.__table__.create(bind=engine, checkfirst=True)
    ConversationMessage.__table__.create(bind=engine, checkfirst=True)
    UserMemory.__table__.create(bind=engine, checkfirst=True)
    EpisodicMemory.__table__.create(bind=engine, checkfirst=True)


def migrate_ai_conversations():
    db = SessionLocal()
    migrated = 0
    try:
        advising_sessions: List[AdvisingSession] = (
            db.query(AdvisingSession)
            .filter(
                AdvisingSession.session_type == "ai_chat",
                AdvisingSession.ai_conversation.isnot(None),
                AdvisingSession.ai_conversation != "",
            )
            .all()
        )

        for advising_session in advising_sessions:
            student: Student | None = advising_session.student
            if not student or not student.user:
                continue

            existing = (
                db.query(ConversationSession)
                .filter(ConversationSession.advising_session_id == advising_session.id)
                .first()
            )
            if existing:
                continue

            conversation = ConversationSession(
                advising_session_id=advising_session.id,
                user_id=student.user_id,
                student_id=student.id,
                role="student_ai",
                title=advising_session.topic or "AI Advisor",
                status=advising_session.status or "open",
                summary=advising_session.summary,
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)

            try:
                history = json.loads(advising_session.ai_conversation)
            except (json.JSONDecodeError, TypeError):
                history = []

            for item in history:
                role = item.get("role") or "assistant"
                content = item.get("content") or ""
                agent = item.get("agent")
                agent_name = item.get("agent_name")
                metadata = {
                    "system_agent": item.get("system_agent"),
                    "raw_agent_profile": item.get("agent_profile"),
                }
                message = ConversationMessage(
                    conversation_id=conversation.id,
                    role=role,
                    content=content,
                    agent_type=agent,
                    agent_name=agent_name,
                    metadata=metadata,
                )
                db.add(message)
            db.commit()
            migrated += 1

        print(f"✓ Migrated {migrated} advising sessions into conversation history.")
    finally:
        db.close()


def main():
    ensure_tables()
    migrate_ai_conversations()


if __name__ == "__main__":
    main()
