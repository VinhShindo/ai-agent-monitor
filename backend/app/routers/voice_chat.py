"""
Voice Chat proxy — wraps FPT.ai TTS and STT so the API key stays server-side.
Also provides /voice/ask for fast direct LLM responses (no multi-agent overhead).
"""

import logging
import asyncio
import httpx
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List

from app.models.user import User
from app.services.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["Voice Chat"])

FPT_API_KEY = "EOrnBQakyqkO3LkiHNvl0II58WUun55v"
TTS_URL = "https://api.fpt.ai/hmi/tts/v5"
STT_URL = "https://api.fpt.ai/hmi/asr/general"


class TTSRequest(BaseModel):
    text: str
    voice: str = "leminh"   # banmai / leminh / thuminh / giahuy
    speed: str = ""         # "" = normal, "-1" = slower, "1" = faster


@router.post("/tts")
async def text_to_speech(
    body: TTSRequest,
    current_user: User = Depends(get_current_user),
):
    """Proxy TTS request đến FPT.ai, trả về audio/mpeg stream."""
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="Văn bản không được để trống")
    if len(body.text) > 3000:
        raise HTTPException(status_code=400, detail="Văn bản quá dài (tối đa 3000 ký tự)")

    headers = {
        "api-key": FPT_API_KEY,
        "speed": body.speed,
        "voice": body.voice,
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(TTS_URL, data=body.text.encode("utf-8"), headers=headers)
        
        if resp.status_code != 200:
            logger.error(f"FPT TTS error {resp.status_code}: {resp.text[:200]}")
            raise HTTPException(status_code=502, detail="Lỗi kết nối FPT TTS")
        
        # FPT trả về JSON với trường async và URL audio, hoặc audio trực tiếp
        content_type = resp.headers.get("content-type", "")
        if "application/json" in content_type:
            data = resp.json()
            # FPT trả về { "error": 0, "async": "https://..." }
            async_url = data.get("async")
            if not async_url:
                raise HTTPException(status_code=502, detail=f"FPT TTS: {data}")
            # FPT cần vài giây để generate audio — retry tối đa 6 lần
            async with httpx.AsyncClient(timeout=30) as client:
                audio_content = None
                for attempt in range(6):
                    await asyncio.sleep(0.8 + attempt * 0.5)  # 0.8s, 1.3s, 1.8s, ...
                    audio_resp = await client.get(async_url)
                    if audio_resp.status_code == 200:
                        audio_content = audio_resp.content
                        break
                    logger.warning(f"TTS async URL attempt {attempt+1}: {audio_resp.status_code}")
                if audio_content is None:
                    raise HTTPException(status_code=502, detail="FPT TTS: audio chưa sẵn sàng")
            return StreamingResponse(
                iter([audio_content]),
                media_type="audio/mpeg",
                headers={"Content-Disposition": "inline; filename=tts.mp3"},
            )
        else:
            return StreamingResponse(
                iter([resp.content]),
                media_type="audio/mpeg",
                headers={"Content-Disposition": "inline; filename=tts.mp3"},
            )

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="FPT TTS timeout")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"TTS proxy error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stt")
async def speech_to_text(
    audio: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """Proxy STT request đến FPT.ai. Nhận file audio, trả về transcript JSON."""
    allowed = {"audio/wav", "audio/mpeg", "audio/mp3", "audio/webm", "audio/ogg", "audio/x-wav"}
    if audio.content_type and audio.content_type not in allowed:
        # Accept anyway — browser sometimes sends wrong mime
        logger.warning(f"STT received content_type={audio.content_type}")

    audio_bytes = await audio.read()
    if len(audio_bytes) == 0:
        raise HTTPException(status_code=400, detail="File audio trống")
    if len(audio_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File audio quá lớn (tối đa 10MB)")

    headers = {"api-key": FPT_API_KEY}

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(STT_URL, data=audio_bytes, headers=headers)

        if resp.status_code != 200:
            logger.error(f"FPT STT error {resp.status_code}: {resp.text[:200]}")
            raise HTTPException(status_code=502, detail="Lỗi kết nối FPT STT")

        data = resp.json()
        # FPT trả về { "hypotheses": [{"utterance": "...", "likelihood": ...}], "status": "0" }
        return JSONResponse(content=data)

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="FPT STT timeout")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"STT proxy error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── Fast direct AI (no multi-agent) ──────────────────────────────────────────

class AskRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = None   # [{"role": "user"|"assistant", "content": "..."}]


@router.post("/ask")
async def voice_ask(
    body: AskRequest,
    current_user: User = Depends(get_current_user),
):
    """Gọi thẳng LLM (không qua multi-agent) để có câu trả lời nhanh cho voice chat."""
    from app.services.openrouter_ai import openrouter_service

    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")

    system_prompt = (
        "Bạn là Lion, trợ lý AI học vụ của Trường Đại học Đại Nam (DNU). "
        "Bạn hỗ trợ sinh viên và giảng viên về các vấn đề học vụ, quy chế, thời khóa biểu và thông tin trường. "
        "Trả lời ngắn gọn, rõ ràng, thân thiện. "
        "Vì đây là giao tiếp bằng giọng nói, hãy trả lời bằng văn xuôi tự nhiên, không dùng bullet points, markdown, hay ký tự đặc biệt."
    )

    messages = [{"role": "system", "content": system_prompt}]

    # Attach conversation history (max 6 turns to keep it fast)
    if body.history:
        for h in body.history[-6:]:
            role = h.get("role", "user")
            content = h.get("content") or h.get("text", "")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": body.message})

    try:
        answer = await openrouter_service._make_request(
            messages=messages,
            temperature=0.6,
            max_tokens=400,        # Ngắn gọn cho voice
            model_preference="fast",
        )
        return JSONResponse(content={"answer": answer})
    except Exception as e:
        logger.error(f"Voice ask error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
