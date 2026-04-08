"""
General AI Chat streaming endpoint — accessible to all authenticated roles.
Routes to the appropriate multi-agent system based on user role.
"""

import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.advising import ChatMessage
from app.services.auth import get_current_user
from app.agents.orchestrator import multi_agent_system, lecturer_multi_agent_system
from app.services.conversation_service import conversation_service
from app.services.summary_service import summary_service
from app.services.memory_service import memory_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI Chat"])


@router.post("/chat/stream")
async def general_ai_chat_stream(
    chat_message: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Streaming AI chatbot — dùng chung cho tất cả các role."""

    if not chat_message.message or not chat_message.message.strip():
        raise HTTPException(status_code=400, detail="Tin nhắn không được để trống")
    if len(chat_message.message) > 5000:
        raise HTTPException(status_code=400, detail="Tin nhắn quá dài (tối đa 5000 ký tự)")

    role = current_user.role  # 'student' | 'lecturer' | 'advisor' | 'staff' | 'admin'

    # Pick appropriate agent system
    if role == "student":
        agent_system = multi_agent_system
    else:
        agent_system = lecturer_multi_agent_system

    role_label_map = {
        "student": "Sinh viên",
        "lecturer": "Giảng viên",
        "advisor": "Cố vấn học tập",
        "staff": "Nhân viên",
        "admin": "Quản trị viên",
    }
    session_title = f"AI Chatbot ({role_label_map.get(role, role)})"

    conversation_session = conversation_service.get_or_create_session(
        db,
        user_id=current_user.id,
        role=f"{role}_ai_chatbot",
        title=session_title,
    )

    user_info = {
        "full_name": current_user.full_name,
        "role": role,
    }

    async def event_generator():
        try:
            conversation_context = await conversation_service.prepare_context(
                db, conversation_session, summary_service=summary_service
            )
            memories = memory_service.retrieve_memories(
                db, user_id=current_user.id, query=chat_message.message, limit=5
            )
            memory_snippets = [mem.content for mem in memories]

            context = {
                "user_info": user_info,
                "conversation_history": conversation_context.history,
                "conversation_summary": conversation_context.summary,
                "long_term_memories": memory_snippets,
            }

            yield f"data: {json.dumps({'type': 'start', 'message': 'Đang xử lý câu hỏi...'}, ensure_ascii=False)}\n\n"

            final_answer = ""
            agent_used = "general"

            async for event in agent_system.process_stream(
                message=chat_message.message,
                context=context,
                preferred_agent=chat_message.preferred_agent,
                model_preference=chat_message.model_preference or "fast",
                db=db,
            ):
                if event.get("type") == "answer":
                    final_answer = event.get("content") or event.get("content_full") or ""
                elif event.get("type") == "routing":
                    agent_used = event.get("agent", "general")
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            # Persist conversation after streaming
            if final_answer:
                try:
                    conversation_service.append_message(
                        db, conversation_session, role="user",
                        content=chat_message.message, agent_type=agent_used,
                    )
                    assistant_msg = conversation_service.append_message(
                        db, conversation_session, role="assistant",
                        content=final_answer, agent_type=agent_used,
                    )
                    await memory_service.maybe_extract_and_store(
                        db, user_id=current_user.id,
                        user_message=chat_message.message,
                        assistant_message=final_answer,
                        source_message_id=assistant_msg.id,
                    )
                    db.commit()
                except Exception as save_err:
                    logger.error(f"Error saving chatbot conversation: {save_err}")

        except Exception as e:
            logger.error(f"Error in general AI chat streaming: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
