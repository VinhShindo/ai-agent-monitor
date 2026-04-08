from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.models.direct_message import DirectMessage
from app.services.auth import get_current_user

router = APIRouter(prefix="/messages", tags=["Direct Messages"])


class MessageCreate(BaseModel):
    content: str


class MessageResponse(BaseModel):
    id: int
    sender_id: int
    sender_name: str
    recipient_id: int
    content: str
    is_read: bool
    created_at: str

    class Config:
        from_attributes = True


@router.get("/{partner_user_id}", response_model=List[MessageResponse])
async def get_conversation(
    partner_user_id: int,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lấy lịch sử tin nhắn với một người dùng"""
    partner = db.query(User).filter(User.id == partner_user_id).first()
    if not partner:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")

    messages = (
        db.query(DirectMessage)
        .filter(
            or_(
                and_(DirectMessage.sender_id == current_user.id, DirectMessage.recipient_id == partner_user_id),
                and_(DirectMessage.sender_id == partner_user_id, DirectMessage.recipient_id == current_user.id),
            )
        )
        .order_by(DirectMessage.created_at.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    # Mark incoming messages as read
    unread_ids = [m.id for m in messages if m.recipient_id == current_user.id and not m.is_read]
    if unread_ids:
        db.query(DirectMessage).filter(DirectMessage.id.in_(unread_ids)).update(
            {"is_read": True}, synchronize_session=False
        )
        db.commit()

    return [
        MessageResponse(
            id=m.id,
            sender_id=m.sender_id,
            sender_name=m.sender.full_name or m.sender.email,
            recipient_id=m.recipient_id,
            content=m.content,
            is_read=m.is_read,
            created_at=m.created_at.isoformat(),
        )
        for m in messages
    ]


@router.post("/{partner_user_id}", response_model=MessageResponse)
async def send_message(
    partner_user_id: int,
    body: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Gửi tin nhắn đến một người dùng"""
    if not body.content.strip():
        raise HTTPException(status_code=400, detail="Nội dung tin nhắn không được trống")

    partner = db.query(User).filter(User.id == partner_user_id).first()
    if not partner:
        raise HTTPException(status_code=404, detail="Không tìm thấy người nhận")

    msg = DirectMessage(
        sender_id=current_user.id,
        recipient_id=partner_user_id,
        content=body.content.strip(),
        is_read=False,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    return MessageResponse(
        id=msg.id,
        sender_id=msg.sender_id,
        sender_name=current_user.full_name or current_user.email,
        recipient_id=msg.recipient_id,
        content=msg.content,
        is_read=msg.is_read,
        created_at=msg.created_at.isoformat(),
    )


@router.get("")
async def get_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lấy danh sách hội thoại (partner + recent message + unread count)"""
    from sqlalchemy import func

    # partners who sent/received messages with current user
    partner_ids_sent = (
        db.query(DirectMessage.recipient_id)
        .filter(DirectMessage.sender_id == current_user.id)
        .distinct()
    )
    partner_ids_recv = (
        db.query(DirectMessage.sender_id)
        .filter(DirectMessage.recipient_id == current_user.id)
        .distinct()
    )

    partner_ids = {r[0] for r in partner_ids_sent.all()} | {r[0] for r in partner_ids_recv.all()}

    result = []
    for pid in partner_ids:
        partner = db.query(User).filter(User.id == pid).first()
        if not partner:
            continue

        last_msg = (
            db.query(DirectMessage)
            .filter(
                or_(
                    and_(DirectMessage.sender_id == current_user.id, DirectMessage.recipient_id == pid),
                    and_(DirectMessage.sender_id == pid, DirectMessage.recipient_id == current_user.id),
                )
            )
            .order_by(DirectMessage.created_at.desc())
            .first()
        )

        unread_count = (
            db.query(func.count(DirectMessage.id))
            .filter(DirectMessage.sender_id == pid, DirectMessage.recipient_id == current_user.id, DirectMessage.is_read == False)
            .scalar()
        )

        result.append({
            "partner_user_id": pid,
            "partner_name": partner.full_name or partner.email,
            "partner_role": partner.role.name if partner.role else None,
            "last_message": last_msg.content if last_msg else None,
            "last_message_at": last_msg.created_at.isoformat() if last_msg and last_msg.created_at else None,
            "unread_count": unread_count or 0,
        })

    result.sort(key=lambda x: x["last_message_at"] or "", reverse=True)
    return result
