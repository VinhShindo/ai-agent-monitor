"""
Agent Memory Model
Stores user preferences, constraints, and inferred facts for personalization
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
import enum

from app.database import Base


class MemoryType(str, enum.Enum):
    """Types of memories agent can store"""
    PREFERENCE = "preference"  # User preferences (e.g., prefers morning classes)
    CONSTRAINT = "constraint"  # Hard constraints (e.g., cannot attend Saturday)
    HABIT = "habit"  # Behavioral patterns
    FACT = "fact"  # Factual information 
    CONTEXT = "context"  # Conversation context
    RELATIONSHIP = "relationship"  # Relationship with other entities


class MemorySource(str, enum.Enum):
    """How the memory was obtained"""
    USER_INPUT = "user_input"  # Explicitly stated by user
    INFERRED = "inferred"  # Inferred from behavior/data
    SYSTEM = "system"  # System-provided (non-editable)
    IMPORTED = "imported"  # Imported from external source


class AgentMemory(Base):
    """
    Agent Memory model for storing personalization data
    Allows user control over what agent remembers
    """
    __tablename__ = "agent_memories"

    id = Column(Integer, primary_key=True, index=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Memory identification
    memory_type = Column(SQLEnum(MemoryType), nullable=False, index=True)
    key = Column(String(255), nullable=False, index=True)
    value = Column(JSON, nullable=False)
    
    # Source and confidence
    source = Column(SQLEnum(MemorySource), default=MemorySource.INFERRED, nullable=False)
    confidence = Column(Float, default=1.0)  # 0-1 confidence score
    
    # Context
    context = Column(Text)  # How/why this was learned
    evidence = Column(JSON)  # Supporting evidence
    
    # Control
    is_editable = Column(Boolean, default=True)  # Can user modify?
    is_deletable = Column(Boolean, default=True)  # Can user delete?
    is_active = Column(Boolean, default=True)  # Currently being used?
    
    # Usage tracking
    usage_count = Column(Integer, default=0)  # How often used
    last_used_at = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime)  # Optional expiration
    
    # Extra
    tags = Column(JSON, default=list)
    extra_data = Column(JSON)
    
    # Relationships
    user = relationship("User", backref="agent_memories")

    def __repr__(self):
        return f"<AgentMemory {self.id}: {self.key} ({self.memory_type.value})>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "memory_type": self.memory_type.value if self.memory_type else None,
            "key": self.key,
            "value": self.value,
            "source": self.source.value if self.source else None,
            "confidence": self.confidence,
            "context": self.context,
            "evidence": self.evidence,
            "is_editable": self.is_editable,
            "is_deletable": self.is_deletable,
            "is_active": self.is_active,
            "usage_count": self.usage_count,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "tags": self.tags,
            "extra_data": self.extra_data,
        }

    def mark_used(self):
        """Mark memory as used"""
        self.usage_count = (self.usage_count or 0) + 1
        self.last_used_at = datetime.utcnow()

    def is_expired(self) -> bool:
        """Check if memory has expired"""
        if self.expires_at:
            return datetime.utcnow() > self.expires_at
        return False

    def decay_confidence(self, factor: float = 0.95):
        """Decay confidence over time for inferred memories"""
        if self.source == MemorySource.INFERRED:
            self.confidence = max(0.1, self.confidence * factor)

    @classmethod
    def create_preference(cls, user_id: int, key: str, value: any, 
                         source: MemorySource = MemorySource.USER_INPUT,
                         confidence: float = 1.0):
        """Factory method to create preference memory"""
        return cls(
            user_id=user_id,
            memory_type=MemoryType.PREFERENCE,
            key=key,
            value=value,
            source=source,
            confidence=confidence,
            is_editable=True,
            is_deletable=True
        )

    @classmethod
    def create_constraint(cls, user_id: int, key: str, value: any,
                         source: MemorySource = MemorySource.USER_INPUT):
        """Factory method to create constraint memory"""
        return cls(
            user_id=user_id,
            memory_type=MemoryType.CONSTRAINT,
            key=key,
            value=value,
            source=source,
            confidence=1.0,  # Constraints are always high confidence
            is_editable=True,
            is_deletable=True
        )

    @classmethod
    def create_system_fact(cls, user_id: int, key: str, value: any):
        """Factory method to create system fact (non-editable)"""
        return cls(
            user_id=user_id,
            memory_type=MemoryType.FACT,
            key=key,
            value=value,
            source=MemorySource.SYSTEM,
            confidence=1.0,
            is_editable=False,
            is_deletable=False
        )
