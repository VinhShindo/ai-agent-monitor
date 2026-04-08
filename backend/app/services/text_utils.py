import math
import re
from typing import Iterable


def estimate_token_count(text: str | None) -> int:
    """
    Rough token estimator (OpenAI-like).
    Assumes ~0.75 tokens per word + punctuation adjustments.
    """
    if not text:
        return 0
    # Normalize whitespace
    cleaned = re.sub(r"\s+", " ", text.strip())
    if not cleaned:
        return 0
    words = cleaned.split(" ")
    word_tokens = len(words)
    punctuation_bonus = sum(cleaned.count(ch) for ch in [",", ".", "?", "!", ";", ":"])
    return max(1, int(math.ceil(word_tokens * 0.75 + punctuation_bonus * 0.25)))


def aggregate_token_estimate(parts: Iterable[str | None]) -> int:
    return sum(estimate_token_count(p) for p in parts if p)


def truncate_text(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 3)].rstrip() + "..."
