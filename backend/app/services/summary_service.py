from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from app.services.openrouter_ai import openrouter_service
from app.services.text_utils import aggregate_token_estimate


SUMMARY_TEMPLATE = """Bạn là hệ thống tóm tắt cuộc hội thoại AI cố vấn học tập.

== Conversation Summary (existing) ==
{existing_summary}

== New Messages ==
{messages_block}

Hãy cập nhật summary với cấu trúc:
- Goal hiện tại
- Quyết định/đề xuất đã chốt
- Thông tin/constraints quan trọng người dùng cung cấp
- TODO/Next steps
- Facts kỹ thuật quan trọng

Giữ nội dung súc tích, tiếng Việt.
"""


@dataclass
class SummaryResult:
    text: str
    tokens: int


class SummaryService:
    def __init__(self):
        self.llm = openrouter_service

    async def summarize(
        self,
        existing_summary: Optional[str],
        messages: Iterable,
    ) -> SummaryResult:
        existing_summary = existing_summary or "Chưa có summary."
        formatted_messages = "\n---\n".join(
            f"{m.created_at.isoformat()} | {m.role.upper()}:\n{m.content}"
            for m in messages
        )
        prompt = SUMMARY_TEMPLATE.format(
            existing_summary=existing_summary,
            messages_block=formatted_messages or "(Không có tin nhắn mới)",
        )
        summary_text = await self.llm.generate_content(prompt)
        token_estimate = aggregate_token_estimate([summary_text])
        return SummaryResult(text=summary_text.strip(), tokens=token_estimate)


summary_service = SummaryService()
