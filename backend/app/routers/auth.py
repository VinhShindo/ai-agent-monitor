from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from pathlib import Path
import shutil, uuid
from app.database import get_db
from app.models.user import User, LoginHistory
from app.schemas.user import Token, LoginRequest, ChangePasswordRequest, ForgotPasswordRequest, UserProfileResponse
from app.services.auth import (
    verify_password, get_password_hash, create_access_token,
    get_current_user
)
from app.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=Token)
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Đăng nhập"""
    user = db.query(User).filter(User.email == form_data.username).first()
    ip = request.client.host if request.client else "unknown"
    ua = request.headers.get("user-agent", "")[:500]

    if not user or not verify_password(form_data.password, user.hashed_password):
        # Record failed attempt if user exists
        if user:
            db.add(LoginHistory(user_id=user.id, ip_address=ip, user_agent=ua, status="failed"))
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Tài khoản đã bị vô hiệu hóa")

    # Record successful login
    db.add(LoginHistory(user_id=user.id, ip_address=ip, user_agent=ua, status="success"))
    db.commit()

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={
            "sub": user.email,
            "user_id": user.id,
            "role": user.role.name
        },
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """Đăng xuất"""
    # In a real app, you might want to blacklist the token
    return {"message": "Đăng xuất thành công"}

@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """Quên mật khẩu - gửi email reset"""
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        # Don't reveal if email exists
        return {"message": "Nếu email tồn tại, bạn sẽ nhận được hướng dẫn đặt lại mật khẩu"}
    
    # TODO: Send reset email
    return {"message": "Nếu email tồn tại, bạn sẽ nhận được hướng dẫn đặt lại mật khẩu"}

@router.put("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Đổi mật khẩu"""
    if not verify_password(request.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Mật khẩu cũ không đúng")
    
    current_user.hashed_password = get_password_hash(request.new_password)
    db.commit()
    return {"message": "Đổi mật khẩu thành công"}

@router.get("/me", response_model=UserProfileResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lấy thông tin user hiện tại"""
    student_id = None
    if current_user.role.name == "student" and current_user.student:
        student_id = current_user.student.id
    
    return UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        phone=current_user.phone,
        role=current_user.role.name,
        student_id=student_id,
        avatar_url=current_user.avatar_url,
    )


AVATAR_DIR = Path("uploads/avatars")
AVATAR_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/upload-avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload ảnh đại diện"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận file ảnh")
    if file.size and file.size > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File quá lớn (tối đa 5MB)")

    ext = Path(file.filename).suffix.lower() if file.filename else ".jpg"
    filename = f"{current_user.id}_{uuid.uuid4().hex[:8]}{ext}"
    dest = AVATAR_DIR / filename

    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    avatar_url = f"/uploads/avatars/{filename}"
    current_user.avatar_url = avatar_url
    db.commit()
    return {"avatar_url": avatar_url}


@router.get("/login-history")
async def get_login_history(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lịch sử đăng nhập"""
    records = (
        db.query(LoginHistory)
        .filter(LoginHistory.user_id == current_user.id)
        .order_by(LoginHistory.login_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "ip_address": r.ip_address,
            "user_agent": r.user_agent,
            "login_at": r.login_at.isoformat() if r.login_at else None,
            "status": r.status,
        }
        for r in records
    ]
