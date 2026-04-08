"""
AI Configuration model – stores platform settings, API keys, and model choices in DB.
API keys are stored with simple base64 obfuscation (not true encryption,
but prevents casual reading from the database file).
"""

import base64
import json
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from app.database import Base


def _encode(value: str) -> str:
    """Simple obfuscation for API keys stored in DB"""
    return base64.b64encode(value.encode()).decode()


def _decode(value: str) -> str:
    """Decode obfuscated value"""
    try:
        return base64.b64decode(value.encode()).decode()
    except Exception:
        return value  # fallback: return as-is if not encoded


class AIConfig(Base):
    __tablename__ = "ai_config"

    id = Column(Integer, primary_key=True, default=1)
    # Active platform: "openrouter", "groq", "gemini"
    active_platform = Column(String(50), default="openrouter", nullable=False)
    # API keys stored as JSON array of base64-encoded strings
    api_keys_encrypted = Column(Text, default="[]", nullable=False)
    # Model choices
    fast_model = Column(String(200), default="meta-llama/llama-3.3-70b-instruct:free", nullable=False)
    deep_model = Column(String(200), default="deepseek/deepseek-r1-0528:free", nullable=False)
    # Fallback models as JSON arrays
    fast_fallbacks_json = Column(Text, default="[]", nullable=False)
    deep_fallbacks_json = Column(Text, default="[]", nullable=False)
    # Metadata
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = Column(String(100), nullable=True)

    # ── helpers ──────────────────────────

    def set_api_keys(self, keys: list[str]):
        """Encode and store API keys"""
        encoded = [_encode(k) for k in keys]
        self.api_keys_encrypted = json.dumps(encoded)

    def get_api_keys(self) -> list[str]:
        """Decode stored API keys"""
        try:
            encoded = json.loads(self.api_keys_encrypted or "[]")
            return [_decode(k) for k in encoded]
        except (json.JSONDecodeError, Exception):
            return []

    def set_fast_fallbacks(self, models: list[str]):
        self.fast_fallbacks_json = json.dumps(models)

    def get_fast_fallbacks(self) -> list[str]:
        try:
            return json.loads(self.fast_fallbacks_json or "[]")
        except json.JSONDecodeError:
            return []

    def set_deep_fallbacks(self, models: list[str]):
        self.deep_fallbacks_json = json.dumps(models)

    def get_deep_fallbacks(self) -> list[str]:
        try:
            return json.loads(self.deep_fallbacks_json or "[]")
        except json.JSONDecodeError:
            return []

    def to_dict(self) -> dict:
        """Return config as a plain dictionary (keys decoded)"""
        return {
            "active_platform": self.active_platform,
            "api_keys": self.get_api_keys(),
            "fast_model": self.fast_model,
            "deep_model": self.deep_model,
            "fast_fallbacks": self.get_fast_fallbacks(),
            "deep_fallbacks": self.get_deep_fallbacks(),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "updated_by": self.updated_by,
        }
