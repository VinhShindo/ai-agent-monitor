"""
Memory Service
Handles agent memory management (preferences, facts, constraints)
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, cast, String
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import hashlib
import json
import re
import unicodedata

from app.models.agent_memory import AgentMemory, MemoryType, MemorySource


class MemoryService:
    """Service for managing agent memories"""

    def __init__(self, db: Session):
        self.db = db

    def create_memory(
        self,
        user_id: int,
        key: str,
        value: Dict,
        memory_type: MemoryType = MemoryType.FACT,
        source: MemorySource = MemorySource.SYSTEM,
        confidence: float = 1.0,
        is_editable: bool = True,
        expires_at: datetime = None,
        context: Dict = None,
        tags: List[str] = None,
    ) -> AgentMemory:
        """Create a new memory"""
        serialized_context = self._serialize_context(context)

        # Check if memory with same key exists for this user
        existing = (
            self.db.query(AgentMemory)
            .filter(
                AgentMemory.user_id == user_id,
                AgentMemory.key == key,
                AgentMemory.is_active == True,
            )
            .first()
        )

        if existing:
            # Update existing memory
            existing.value = value
            existing.memory_type = memory_type
            existing.confidence = confidence
            existing.source = source
            existing.updated_at = datetime.utcnow()
            if serialized_context is not None:
                existing.context = serialized_context
            if tags is not None:
                existing.tags = tags
            if expires_at:
                existing.expires_at = expires_at
            
            self.db.commit()
            self.db.refresh(existing)
            return existing

        # Create new memory
        memory = AgentMemory(
            user_id=user_id,
            memory_type=memory_type,
            key=key,
            value=value,
            source=source,
            confidence=confidence,
            is_editable=is_editable,
            expires_at=expires_at,
            context=serialized_context,
            tags=tags or [],
        )
        self.db.add(memory)
        self.db.commit()
        self.db.refresh(memory)
        return memory

    @staticmethod
    def _serialize_context(context: Any) -> Optional[str]:
        """Persist memory context as text to match DB column type."""
        if context is None:
            return None
        if isinstance(context, str):
            return context
        try:
            return json.dumps(context, ensure_ascii=False)
        except Exception:
            return str(context)

    def get_memory(self, memory_id: int) -> Optional[AgentMemory]:
        """Get a memory by ID"""
        return self.db.query(AgentMemory).filter(AgentMemory.id == memory_id).first()

    def get_user_memories(
        self,
        user_id: int,
        memory_type: Optional[MemoryType] = None,
        source: Optional[MemorySource] = None,
        search_query: str = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[AgentMemory]:
        """Get memories for a user"""
        query = self.db.query(AgentMemory).filter(
            AgentMemory.user_id == user_id,
            AgentMemory.is_active == True,
        )

        if memory_type:
            query = query.filter(AgentMemory.memory_type == memory_type)

        if source:
            query = query.filter(AgentMemory.source == source)

        if search_query:
            search_pattern = f"%{search_query}%"
            # Fix: cast value (JSON) to string for searching
            query = query.filter(
                or_(
                    AgentMemory.key.ilike(search_pattern),
                    cast(AgentMemory.value, String).ilike(search_pattern),
                )
            )

        return (
            query.order_by(AgentMemory.usage_count.desc(), AgentMemory.updated_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def search_memories(
        self,
        user_id: int,
        query_text: str,
        limit: int = 10,
    ) -> List[AgentMemory]:
        """Search relevant memories by key, value, and tags with lightweight ranking."""
        query_text = (query_text or "").strip()
        base_query = self.db.query(AgentMemory).filter(
            AgentMemory.user_id == user_id,
            AgentMemory.is_active == True,
        )

        if not query_text:
            return (
                base_query
                .order_by(AgentMemory.confidence.desc(), AgentMemory.updated_at.desc())
                .limit(limit)
                .all()
            )

        search_pattern = f"%{query_text}%"
        filtered_query = base_query.filter(
            or_(
                AgentMemory.key.ilike(search_pattern),
                cast(AgentMemory.value, String).ilike(search_pattern),
                cast(AgentMemory.tags, String).ilike(search_pattern),
            )
        )

        candidates = (
            filtered_query
            .order_by(AgentMemory.confidence.desc(), AgentMemory.updated_at.desc())
            .limit(max(limit * 6, 24))
            .all()
        )

        if not candidates:
            # Fallback: broaden match with tokenized query
            tokens = [t for t in re.split(r"\s+", query_text.lower()) if len(t) >= 3]
            if tokens:
                token_filters = [
                    or_(
                        AgentMemory.key.ilike(f"%{tok}%"),
                        cast(AgentMemory.value, String).ilike(f"%{tok}%"),
                        cast(AgentMemory.tags, String).ilike(f"%{tok}%"),
                    )
                    for tok in tokens
                ]
                candidates = (
                    base_query
                    .filter(or_(*token_filters))
                    .order_by(AgentMemory.confidence.desc(), AgentMemory.updated_at.desc())
                    .limit(max(limit * 6, 24))
                    .all()
                )

        ranked = sorted(
            candidates,
            key=lambda m: self._memory_relevance_score(m, query_text),
            reverse=True,
        )
        return ranked[:limit]

    @staticmethod
    def _memory_relevance_score(memory: AgentMemory, query_text: str) -> float:
        """Simple lexical relevance scoring for memory retrieval."""
        key_text = (memory.key or "").lower()
        try:
            value_text = (
                json.dumps(memory.value, ensure_ascii=False)
                if isinstance(memory.value, (dict, list))
                else str(memory.value or "")
            ).lower()
        except Exception:
            value_text = str(memory.value or "").lower()
        try:
            tags_text = (
                " ".join(memory.tags)
                if isinstance(memory.tags, list)
                else str(memory.tags or "")
            ).lower()
        except Exception:
            tags_text = ""

        haystack = f"{key_text} {value_text} {tags_text}"
        q = query_text.lower().strip()
        tokens = [t for t in re.split(r"\s+", q) if len(t) >= 2]

        score = float(memory.confidence or 0.0)
        if q and q in haystack:
            score += 2.0
        score += sum(0.35 for tok in tokens if tok in haystack)
        score += min((memory.usage_count or 0) * 0.05, 1.0)

        updated_at = memory.updated_at or memory.created_at
        if updated_at:
            age_days = max((datetime.utcnow() - updated_at).days, 0)
            score -= min(age_days * 0.01, 0.5)

        return score

    def get_memories_by_keys(
        self,
        user_id: int,
        keys: List[str],
    ) -> List[AgentMemory]:
        """Get specific memories by keys"""
        return (
            self.db.query(AgentMemory)
            .filter(
                AgentMemory.user_id == user_id,
                AgentMemory.is_active == True,
                AgentMemory.key.in_(keys),
            )
            .all()
        )

    def update_memory(
        self,
        memory_id: int,
        value: Dict = None,
        confidence: float = None,
        is_editable: bool = None,
    ) -> Optional[AgentMemory]:
        """Update a memory"""
        memory = self.get_memory(memory_id)
        if not memory:
            return None

        if value is not None:
            memory.value = value
        if confidence is not None:
            memory.confidence = confidence
        if is_editable is not None:
            memory.is_editable = is_editable

        memory.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(memory)
        return memory

    def delete_memory(self, memory_id: int, hard_delete: bool = False) -> bool:
        """Delete (or soft delete) a memory"""
        memory = self.get_memory(memory_id)
        if not memory:
            return False

        if hard_delete:
            self.db.delete(memory)
        else:
            memory.is_active = False
            
        self.db.commit()
        return True

    def mark_used(self, memory_ids: List[int]):
        """Mark memories as used (increment usage count)"""
        if not memory_ids:
            return
            
        self.db.query(AgentMemory).filter(
            AgentMemory.id.in_(memory_ids)
        ).update(
            {
                "usage_count": AgentMemory.usage_count + 1,
                "last_used_at": datetime.utcnow()
            },
            synchronize_session=False
        )
        self.db.commit()

    def cleanup_expired_memories(self) -> int:
        """Deactivate expired memories"""
        now = datetime.utcnow()
        result = (
            self.db.query(AgentMemory)
            .filter(
                AgentMemory.is_active == True,
                AgentMemory.expires_at != None,
                AgentMemory.expires_at < now,
            )
            .update({"is_active": False}, synchronize_session=False)
        )
        self.db.commit()
        return result


# ─────────────────────────────────────────────────────────
# Singleton facade used by routers (db passed per-call)
# ─────────────────────────────────────────────────────────
import logging
import dataclasses

_logger = logging.getLogger(__name__)


@dataclasses.dataclass
class _MemoryItem:
    """Lightweight result returned by retrieve_memories."""
    content: str
    key: str
    confidence: float = 1.0


class MemoryServiceFacade:
    """
    Stateless singleton that routers import as ``memory_service``.
    Every method receives ``db: Session`` as first argument so that
    the facade works without holding a long-lived DB session.
    """

    # -- read ---------------------------------------------------------
    def retrieve_memories(
        self,
        db: Session,
        *,
        user_id: int,
        query: str,
        limit: int = 5,
    ) -> List[_MemoryItem]:
        """Search user memories and return lightweight items with .content."""
        try:
            svc = MemoryService(db)
            rows = svc.search_memories(user_id=user_id, query_text=query, limit=limit)
            return [
                _MemoryItem(
                    content=self._value_to_str(r.value),
                    key=r.key,
                    confidence=r.confidence,
                )
                for r in rows
            ]
        except Exception as exc:
            _logger.warning("retrieve_memories failed: %s", exc)
            return []

    # -- write (async) ------------------------------------------------
    async def maybe_extract_and_store(
        self,
        db: Session,
        *,
        user_id: int,
        user_message: str,
        assistant_message: str,
        source_message_id: int = None,
    ) -> None:
        """Best-effort extraction of memorable user facts from one turn."""
        try:
            svc = MemoryService(db)

            raw_message = (user_message or "").strip()
            if not raw_message:
                return

            normalized = self._normalize_text(raw_message)
            candidates: Dict[str, Dict[str, Any]] = {}

            def _remember(
                *,
                key_prefix: str,
                entity: str,
                memory_type: MemoryType,
                confidence: float,
                tags: List[str],
                kind: str,
            ) -> None:
                cleaned_entity = self._clean_phrase(entity)
                if not cleaned_entity or len(cleaned_entity) < 3:
                    return
                key = f"{key_prefix}_{self._slugify(cleaned_entity)}"
                if key in candidates:
                    return

                payload = {
                    "statement": raw_message[:280],
                    "entity": cleaned_entity,
                    "kind": kind,
                }
                if kind == "allergy":
                    payload["allergen"] = cleaned_entity
                elif kind == "goal":
                    payload["goal"] = cleaned_entity
                elif kind == "preference_dislike":
                    payload["avoid"] = cleaned_entity
                elif kind == "preference_like":
                    payload["prefer"] = cleaned_entity
                elif kind == "schedule_constraint":
                    payload["constraint"] = cleaned_entity

                candidates[key] = {
                    "key": key,
                    "value": payload,
                    "memory_type": memory_type,
                    "confidence": confidence,
                    "tags": tags,
                }

            # Health / dietary constraints (high-priority personal facts)
            for pattern in (
                r"\b(?:toi|em|minh|anh|chi)?\s*(?:bi\s+)?di ung(?:\s+voi)?\s+([^,.!?;\n]+)",
                r"\ballergic to\s+([^,.!?;\n]+)",
                r"\b(?:khong an duoc|khong the an)\s+([^,.!?;\n]+)",
            ):
                for match in re.finditer(pattern, normalized):
                    _remember(
                        key_prefix="health_allergy",
                        entity=match.group(1),
                        memory_type=MemoryType.CONSTRAINT,
                        confidence=0.95,
                        tags=["health", "diet", "allergy"],
                        kind="allergy",
                    )

            # Explicit preferences
            for match in re.finditer(
                r"\b(?:toi|em|minh|anh|chi)?\s*khong thich\s+([^,.!?;\n]+)",
                normalized,
            ):
                _remember(
                    key_prefix="preference_avoid",
                    entity=match.group(1),
                    memory_type=MemoryType.PREFERENCE,
                    confidence=0.85,
                    tags=["preference", "negative"],
                    kind="preference_dislike",
                )

            for match in re.finditer(
                r"\b(?:toi|em|minh|anh|chi)?\s*(?:thich|uu tien|prefer)\s+([^,.!?;\n]+)",
                normalized,
            ):
                _remember(
                    key_prefix="preference_like",
                    entity=match.group(1),
                    memory_type=MemoryType.PREFERENCE,
                    confidence=0.8,
                    tags=["preference", "positive"],
                    kind="preference_like",
                )

            # Goal intents stated in chat
            for pattern in (
                r"\b(?:muc tieu(?: cua toi)?(?: la)?|goal(?: is)?|my goal is)\s*[:\-]?\s*([^.!?;\n]+)",
                r"\b(?:toi|em|minh|anh|chi)\s*(?:muon|can)\s*(?:dat|hoan thanh|cai thien)\s+([^.!?;\n]+)",
            ):
                for match in re.finditer(pattern, normalized):
                    _remember(
                        key_prefix="goal_intent",
                        entity=match.group(1),
                        memory_type=MemoryType.FACT,
                        confidence=0.78,
                        tags=["goal", "planning"],
                        kind="goal",
                    )

            # Time/schedule constraints
            for pattern in (
                r"\bkhong the hoc\s+([^,.!?;\n]+)",
                r"\bchi ranh\s+([^,.!?;\n]+)",
            ):
                for match in re.finditer(pattern, normalized):
                    _remember(
                        key_prefix="schedule_constraint",
                        entity=match.group(1),
                        memory_type=MemoryType.CONSTRAINT,
                        confidence=0.88,
                        tags=["schedule", "constraint"],
                        kind="schedule_constraint",
                    )

            # Fallback note for clearly personal statements.
            if not candidates:
                personal_keywords = [
                    "toi", "em", "minh", "muc tieu", "di ung", "khong thich",
                    "thich", "muon", "can", "khong the", "allergic", "prefer",
                ]
                if any(kw in normalized for kw in personal_keywords):
                    digest = hashlib.sha1(raw_message.encode("utf-8")).hexdigest()[:12]
                    key = f"conversation_note_{digest}"
                    candidates[key] = {
                        "key": key,
                        "value": {"statement": raw_message[:280], "kind": "conversation_note"},
                        "memory_type": MemoryType.FACT,
                        "confidence": 0.6,
                        "tags": ["conversation_note"],
                    }

            for item in candidates.values():
                svc.create_memory(
                    user_id=user_id,
                    key=item["key"],
                    value=item["value"],
                    memory_type=item["memory_type"],
                    source=MemorySource.USER_INPUT,
                    confidence=item["confidence"],
                    context={
                        "source_message_id": source_message_id,
                        "extractor": "heuristic_v2",
                    },
                    tags=item["tags"],
                )
        except Exception as exc:
            _logger.warning("maybe_extract_and_store failed: %s", exc)

    # -- helpers ------------------------------------------------------
    @staticmethod
    def _normalize_text(text: str) -> str:
        folded = unicodedata.normalize("NFKD", text or "")
        without_marks = "".join(ch for ch in folded if not unicodedata.combining(ch))
        return without_marks.replace("đ", "d").replace("Đ", "d").lower()

    @staticmethod
    def _clean_phrase(phrase: str) -> str:
        cleaned = re.sub(r"\s+", " ", (phrase or "").strip())
        return cleaned.strip(" .,:;!?-_")

    @classmethod
    def _slugify(cls, text: str) -> str:
        normalized = cls._normalize_text(text)
        slug = re.sub(r"[^a-z0-9]+", "_", normalized).strip("_")
        if slug:
            return slug[:64]
        digest = hashlib.sha1((text or "unknown").encode("utf-8")).hexdigest()
        return digest[:16]

    @staticmethod
    def _value_to_str(val: Any) -> str:
        if isinstance(val, str):
            return val
        if isinstance(val, dict):
            if val.get("kind") == "allergy" and val.get("allergen"):
                return f"Nguoi dung di ung: {val.get('allergen')}"
            if val.get("kind") == "schedule_constraint" and val.get("constraint"):
                return f"Rang buoc lich: {val.get('constraint')}"
            # Try common keys
            for k in ("statement", "text", "content", "summary", "goal", "prefer", "avoid", "user", "note"):
                if k in val:
                    return str(val[k])
            import json as _json
            return _json.dumps(val, ensure_ascii=False)
        return str(val)


memory_service = MemoryServiceFacade()
