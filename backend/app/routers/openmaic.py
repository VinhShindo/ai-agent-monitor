from datetime import datetime, timezone
from urllib.parse import urljoin

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config import settings
from app.models.user import User
from app.services.auth import get_current_user


router = APIRouter(prefix="/integrations/openmaic", tags=["EduConnectX Integration"])


class OpenMAICStatusResponse(BaseModel):
    service: str
    base_url: str
    health_url: str
    online: bool
    status_code: int | None
    message: str
    checked_at: str


@router.get("/status", response_model=OpenMAICStatusResponse)
async def get_openmaic_status(current_user: User = Depends(get_current_user)):
    """Return EduConnectX reachability and URL so frontend can embed it safely."""
    _ = current_user  # auth guard only

    base_url = settings.OPENMAIC_URL.strip().rstrip("/")
    health_path = settings.OPENMAIC_HEALTH_PATH.strip() or "/"
    health_url = urljoin(f"{base_url}/", health_path.lstrip("/"))

    online = False
    status_code = None
    message = "EduConnectX chưa sẵn sàng"

    try:
        async with httpx.AsyncClient(
            timeout=settings.OPENMAIC_REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
        ) as client:
            response = await client.get(health_url)

        status_code = response.status_code
        online = response.status_code < 500
        if online:
            message = "EduConnectX đang hoạt động"
        else:
            message = f"EduConnectX trả về mã {response.status_code}"
    except Exception as exc:
        message = f"Không kết nối được EduConnectX: {exc}"

    return OpenMAICStatusResponse(
        service="EduConnectX",
        base_url=base_url,
        health_url=health_url,
        online=online,
        status_code=status_code,
        message=message,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )
