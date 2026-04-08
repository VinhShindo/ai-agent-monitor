from datetime import datetime
from typing import List, Optional, Dict

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.advising import Notification
from app.models.user import User, Role, RoleEnum
from app.schemas.advising import NotificationResponse, NotificationSendRequest
from app.services.auth import get_current_user
from app.services.email_service import email_service

router = APIRouter(prefix="/notifications", tags=["Notifications"])


# ──────────────── WebSocket — per-user real-time notifications ────────────────

class NotificationManager:
    def __init__(self):
        self.active: Dict[int, WebSocket] = {}  # user_id → ws

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        self.active[user_id] = websocket

    def disconnect(self, user_id: int):
        self.active.pop(user_id, None)

    async def push(self, user_id: int, payload: dict):
        ws = self.active.get(user_id)
        if ws:
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(user_id)


notification_manager = NotificationManager()


@router.websocket("/ws/{user_id}")
async def notification_ws(
    websocket: WebSocket,
    user_id: int,
    token: str,
    db: Session = Depends(get_db),
):
    """Real-time notification push for a logged-in user.

    Connect via: ws://host/notifications/ws/{user_id}?token=JWT
    Server pushes: {"type": "notification", "id": ..., "title": ..., ...}
    """
    from app.services.auth import decode_token

    token_data = decode_token(token)
    if not token_data or token_data.user_id != user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        await websocket.close(code=1008, reason="User not found")
        return

    await notification_manager.connect(websocket, user_id)
    try:
        while True:
            # Keep connection alive; client can send ping {"type":"ping"}
            data = await websocket.receive_json()
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        notification_manager.disconnect(user_id)


def _ensure_sender(current_user: User) -> User:
    if current_user.role and current_user.role.name == RoleEnum.STUDENT.value:
        raise HTTPException(status_code=403, detail="Sinh viên không được phép gửi thông báo")
    return current_user


@router.get("", response_model=List[NotificationResponse])
async def get_notifications(
    unread_only: bool = False,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Notification).filter(Notification.recipient_id == current_user.id)

    if unread_only:
        query = query.filter(Notification.is_read.is_(False))

    notifications = query.order_by(Notification.created_at.desc()).limit(limit).all()

    return [
        NotificationResponse(
            id=n.id,
            sender_name=n.sender.full_name if n.sender else "Hệ thống",
            title=n.title,
            content=n.content,
            notification_type=n.notification_type,
            is_read=n.is_read,
            created_at=n.created_at,
        )
        for n in notifications
    ]


@router.get("/sent", response_model=List[NotificationResponse])
async def get_sent_notifications(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lấy danh sách thông báo đã gửi bởi người dùng hiện tại."""
    # Group by title+content+created_at to dedupe (one send → N recipient rows)
    from sqlalchemy import func

    subq = (
        db.query(
            Notification.title,
            Notification.content,
            Notification.notification_type,
            func.min(Notification.created_at).label("created_at"),
            func.count(Notification.recipient_id).label("recipient_count"),
        )
        .filter(Notification.sender_id == current_user.id)
        .group_by(Notification.title, Notification.content, Notification.notification_type)
        .order_by(func.min(Notification.created_at).desc())
        .limit(limit)
        .all()
    )

    result = []
    fake_id = 0
    for row in subq:
        fake_id += 1
        result.append(
            NotificationResponse(
                id=fake_id,
                sender_name=current_user.full_name or current_user.email,
                title=row.title,
                content=row.content,
                notification_type=row.notification_type,
                is_read=True,
                created_at=row.created_at,
                recipient_count=row.recipient_count,
            )
        )
    return result


@router.post("/send")
async def send_notification(
    payload: NotificationSendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sender = _ensure_sender(current_user)

    recipients_query = (
        db.query(User)
        .join(Role)
        .filter(Role.name == payload.target_role.value, User.is_active.is_(True))
    )

    if payload.recipient_ids:
        recipients_query = recipients_query.filter(User.id.in_(payload.recipient_ids))

    recipients = recipients_query.all()

    if not recipients:
        raise HTTPException(status_code=404, detail="Không tìm thấy người nhận phù hợp")

    emails: List[str] = []
    for recipient in recipients:
        db.add(
            Notification(
                sender_id=sender.id,
                recipient_id=recipient.id,
                title=payload.title,
                content=payload.content,
                notification_type=payload.notification_type,
            )
        )
        if recipient.email:
            emails.append(recipient.email)

    db.commit()

    if payload.send_email and emails:
        subject = payload.title
        body = f"{payload.content}\n\n---\nEduConnect"
        html_body = f"""
        <div style='font-family:sans-serif;max-width:600px;margin:auto'>
          <div style='background:#1d4ed8;padding:20px;border-radius:8px 8px 0 0'>
            <h2 style='color:white;margin:0'>📢 {payload.title}</h2>
          </div>
          <div style='padding:20px;border:1px solid #e5e7eb;border-top:none;border-radius:0 0 8px 8px'>
            <p style='color:#374151;line-height:1.6'>{payload.content}</p>
            <hr style='border:none;border-top:1px solid #e5e7eb;margin:20px 0'/>
            <p style='color:#9ca3af;font-size:12px;margin:0'>EduConnect — Hệ thống quản lý đào tạo</p>
          </div>
        </div>
        """
        email_sent = await email_service.send_email_async(emails, subject, body, html_body)
    else:
        email_sent = False

    return {
        "message": f"Đã gửi thông báo cho {len(recipients)} người thuộc role {payload.target_role.value}",
        "recipients_count": len(recipients),
        "email_sent": email_sent,
    }


@router.post("/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notification = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.recipient_id == current_user.id)
        .first()
    )

    if not notification:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo")

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.utcnow()
        db.commit()

    return {"message": "Đã đánh dấu đã đọc"}


@router.post("/mark-all-read")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Đánh dấu tất cả thông báo của người dùng là đã đọc"""
    updated = (
        db.query(Notification)
        .filter(Notification.recipient_id == current_user.id, Notification.is_read == False)
        .all()
    )
    now = datetime.utcnow()
    for notif in updated:
        notif.is_read = True
        notif.read_at = now
    db.commit()
    return {"message": f"Đã đánh dấu {len(updated)} thông báo là đã đọc", "count": len(updated)}


@router.get("/test-smtp")
async def test_smtp(current_user: User = Depends(get_current_user)):
    """Test SMTP connection — admin/staff/lecturer only"""
    if current_user.role.name not in ("admin", "staff", "lecturer"):
        raise HTTPException(status_code=403, detail="Không có quyền")
    return email_service.test_connection()


@router.patch("/{notification_id}")
async def update_notification(
    notification_id: int,
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Sửa thông báo đã gửi (chỉ người gửi)"""
    notif = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.sender_id == current_user.id,
    ).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo hoặc không có quyền")

    if "title" in body:
        notif.title = body["title"]
    if "content" in body:
        notif.content = body["content"]
    db.commit()
    return {"message": "Đã cập nhật thông báo"}


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Xóa thông báo (chỉ người gửi, xóa tất cả bản copy)"""
    notif = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.sender_id == current_user.id,
    ).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo hoặc không có quyền")

    # Delete all copies (same title+content sent to multiple recipients)
    db.query(Notification).filter(
        Notification.sender_id == current_user.id,
        Notification.title == notif.title,
        Notification.content == notif.content,
    ).delete(synchronize_session=False)
    db.commit()
    return {"message": "Đã xóa thông báo"}
