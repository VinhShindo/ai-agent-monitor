"""
Memory Extractor - Automatic Memory Learning from Conversations
Extracts facts, preferences, and constraints from user conversations
"""
import asyncio
import logging
import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.conversation import ConversationSession, ConversationMessage
from app.models.agent_memory import AgentMemory, MemoryType, MemorySource
from app.services.memory_service import MemoryService
from app.services.openrouter_ai import openrouter_service

logger = logging.getLogger(__name__)


class MemoryExtractor:
    """
    Automatic memory extraction system that:
    1. Processes recent conversations
    2. Extracts facts, preferences, and constraints using NLP
    3. Stores extracted memories with confidence scores
    4. Avoids duplicates and validates extractions
    """

    def __init__(self):
        self.is_running = False
        self.poll_interval = 3600  # 1 hour
        self._task: Optional[asyncio.Task] = None
        
        # Extraction patterns (regex + keywords)
        self.preference_patterns = [
            (r"(tôi|mình) (thích|không thích|prefer|hate) (.+)", "preference"),
            (r"(tôi|mình) (muốn|không muốn|want|don't want) (.+)", "preference"),
            (r"(tôi|mình) (hay|thường|usually|often) (.+)", "habit"),
        ]
        
        self.constraint_patterns = [
            (r"(tôi|mình) (không thể|can't|cannot) (.+)", "constraint"),
            (r"(tôi|mình) (phải|must|have to) (.+)", "constraint"),
            (r"deadline (là|is) (.+)", "deadline"),
        ]
        
        self.fact_patterns = [
            (r"(GPA|điểm|grade) (của tôi|của mình|my) (là|is) (.+)", "grade_fact"),
            (r"(tôi|mình|I) (đang học|studying|enrolled in) (.+)", "enrollment_fact"),
            (r"(mục tiêu|goal) (của tôi|của mình|my) (là|is) (.+)", "goal_fact"),
        ]

    async def start(self):
        """Start the memory extractor worker loop"""
        if self.is_running:
            logger.warning("MemoryExtractor already running")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("🧠 MemoryExtractor started - processing conversations every %d seconds", self.poll_interval)

    async def stop(self):
        """Stop the memory extractor"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 MemoryExtractor stopped")

    async def _run_loop(self):
        """Main loop: periodically process recent conversations"""
        while self.is_running:
            try:
                await self._process_recent_conversations()
            except Exception as e:
                logger.error(f"MemoryExtractor loop error: {e}")
                import traceback
                traceback.print_exc()
            
            await asyncio.sleep(self.poll_interval)

    async def _process_recent_conversations(self):
        """Process conversations from the last hour"""
        db: Session = SessionLocal()
        try:
            # Get conversation sessions from last hour that haven't been processed
            since = datetime.utcnow() - timedelta(hours=1)
            
            sessions = db.query(ConversationSession).filter(
                ConversationSession.last_activity_at >= since
            ).all()

            if not sessions:
                logger.debug("No recent conversation sessions to process")
                return

            logger.info(f"🧠 MemoryExtractor: Processing {len(sessions)} recent sessions")

            memories_extracted = 0

            for session in sessions:
                try:
                    extracted = await self._extract_from_session(db, session)
                    memories_extracted += extracted
                except Exception as e:
                    logger.error(f"Error extracting from session {session.id}: {e}")

            logger.info(f"✅ MemoryExtractor: Extracted {memories_extracted} memories")

        finally:
            db.close()

    async def _extract_from_session(self, db: Session, session: ConversationSession) -> int:
        """
        Extract memories from a single conversation session
        Returns: number of memories extracted
        """
        if not session.messages:
            return 0

        memory_service = MemoryService(db)
        memories_created = 0

        # Get user messages (skip agent responses)
        user_messages = [
            msg for msg in session.messages 
            if msg.role == "user"
        ]

        for message in user_messages:
            content = message.content
            if not content or len(content) < 5:
                continue

            # 1. Pattern-based extraction (fast)
            pattern_memories = await self._extract_with_patterns(content, session.user_id)
            
            for memory_data in pattern_memories:
                try:
                    # Check for duplicates
                    existing = memory_service.get_user_memories(
                        user_id=session.user_id,
                        search_query=memory_data["key"],
                        limit=1
                    )
                    
                    if not existing:
                        memory_service.create_memory(
                            user_id=session.user_id,
                            **memory_data
                        )
                        memories_created += 1
                        logger.info(f"  💾 Extracted {memory_data['memory_type'].value}: {memory_data['key']}")
                
                except Exception as e:
                    logger.error(f"Failed to save memory: {e}")

            # 2. LLM-based extraction (slower, more accurate)
            # Only use for longer messages (costs API calls)
            if len(content) > 50:
                llm_memories = await self._extract_with_llm(content, session.user_id)
                
                for memory_data in llm_memories:
                    try:
                        existing = memory_service.get_user_memories(
                            user_id=session.user_id,
                            search_query=memory_data["key"],
                            limit=1
                        )
                        
                        if not existing:
                            memory_service.create_memory(
                                user_id=session.user_id,
                                **memory_data
                            )
                            memories_created += 1
                            logger.info(f"  💾 LLM extracted {memory_data['memory_type'].value}: {memory_data['key']}")
                    
                    except Exception as e:
                        logger.error(f"Failed to save LLM memory: {e}")

        return memories_created

    async def _extract_with_patterns(self, text: str, user_id: int) -> List[Dict]:
        """Extract memories using regex patterns (fast)"""
        memories = []
        
        # 1. Extract preferences
        for pattern, category in self.preference_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                captured = match.group(3) if match.lastindex >= 3 else match.group(0)
                
                # Determine if positive or negative
                full_match = match.group(0)
                is_negative = any(neg in full_match.lower() for neg in ["không", "don't", "hate"])
                
                memories.append({
                    "memory_type": MemoryType.PREFERENCE if category == "preference" else MemoryType.HABIT,
                    "key": f"preference_{captured[:50]}",
                    "value": {
                        "text": captured.strip(),
                        "sentiment": "negative" if is_negative else "positive",
                        "context": full_match
                    },
                    "source": MemorySource.INFERRED,
                    "confidence": 0.7,  # Pattern-based is medium confidence
                    "context": f"Extracted from: '{text[:100]}...'"
                })

        # 2. Extract constraints
        for pattern, category in self.constraint_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                captured = match.group(3) if match.lastindex >= 3 else match.group(2)
                
                memories.append({
                    "memory_type": MemoryType.CONSTRAINT,
                    "key": f"constraint_{captured[:50]}",
                    "value": {
                        "text": captured.strip(),
                        "type": category,
                        "context": match.group(0)
                    },
                    "source": MemorySource.INFERRED,
                    "confidence": 0.8,  # Constraints are high confidence
                    "context": f"Extracted from: '{text[:100]}...'"
                })

        # 3. Extract facts
        for pattern, category in self.fact_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                value_part = match.group(4) if match.lastindex >= 4 else match.group(3)
                
                memories.append({
                    "memory_type": MemoryType.FACT,
                    "key": f"{category}_{user_id}",
                    "value": {
                        "text": value_part.strip(),
                        "category": category,
                        "context": match.group(0)
                    },
                    "source": MemorySource.USER_INPUT,
                    "confidence": 0.9,  # User-stated facts are high confidence
                    "context": f"Extracted from: '{text[:100]}...'"
                })

        return memories

    async def _extract_with_llm(self, text: str, user_id: int) -> List[Dict]:
        """
        Extract memories using LLM (accurate but slower/costly)
        Only use for important/complex messages
        """
        try:
            prompt = f"""Analyze the following user message and extract any:
1. PREFERENCES: Things the user likes/dislikes
2. CONSTRAINTS: Hard requirements or limitations
3. GOALS: Objectives the user wants to achieve
4. FACTS: Factual statements about the user

User message: "{text}"

Respond in JSON array format:
[{{"type": "preference|constraint|goal|fact", "key": "short_key", "value": "extracted_text", "confidence": 0.0-1.0}}]

Only extract if confidence >= 0.6. Return [] if nothing found."""

            response = await openrouter_service.generate_text(
                prompt=prompt,
                model="deepseek/deepseek-chat",
                temperature=0.1,
                max_tokens=500
            )

            # Parse JSON response
            import json
            try:
                extractions = json.loads(response)
            except:
                # Try to extract JSON from markdown code block
                match = re.search(r'```json\s*(\[.*?\])\s*```', response, re.DOTALL)
                if match:
                    extractions = json.loads(match.group(1))
                else:
                    logger.warning(f"Failed to parse LLM response: {response[:100]}")
                    return []

            # Convert to memory format
            memories = []
            for item in extractions:
                if item.get("confidence", 0) < 0.6:
                    continue

                memory_type_map = {
                    "preference": MemoryType.PREFERENCE,
                    "constraint": MemoryType.CONSTRAINT,
                    "goal": MemoryType.FACT,  # Goals stored as facts
                    "fact": MemoryType.FACT
                }

                memory_type = memory_type_map.get(item["type"], MemoryType.FACT)

                memories.append({
                    "memory_type": memory_type,
                    "key": item["key"][:100],
                    "value": {
                        "text": item["value"],
                        "llm_extracted": True
                    },
                    "source": MemorySource.INFERRED,
                    "confidence": float(item["confidence"]),
                    "context": f"LLM extracted from: '{text[:100]}...'"
                })

            return memories

        except Exception as e:
            logger.error(f"LLM extraction error: {e}")
            return []

    async def extract_from_text(self, text: str, user_id: int, db: Session) -> int:
        """
        Manually extract memories from a text (for immediate processing)
        Returns: number of memories extracted
        """
        memory_service = MemoryService(db)
        memories_created = 0

        # Pattern-based
        pattern_memories = await self._extract_with_patterns(text, user_id)
        for memory_data in pattern_memories:
            try:
                existing = memory_service.get_user_memories(
                    user_id=user_id,
                    search_query=memory_data["key"],
                    limit=1
                )
                
                if not existing:
                    memory_service.create_memory(user_id=user_id, **memory_data)
                    memories_created += 1
            except Exception as e:
                logger.error(f"Failed to save memory: {e}")

        # LLM-based (if text is long enough)
        if len(text) > 50:
            llm_memories = await self._extract_with_llm(text, user_id)
            for memory_data in llm_memories:
                try:
                    existing = memory_service.get_user_memories(
                        user_id=user_id,
                        search_query=memory_data["key"],
                        limit=1
                    )
                    
                    if not existing:
                        memory_service.create_memory(user_id=user_id, **memory_data)
                        memories_created += 1
                except Exception as e:
                    logger.error(f"Failed to save LLM memory: {e}")

        return memories_created


# Global singleton instance
memory_extractor = MemoryExtractor()
