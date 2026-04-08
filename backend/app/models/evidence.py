"""
Evidence Model
Tracks the reasoning and sources behind agent recommendations
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
import enum

from app.database import Base


class EvidenceType(str, enum.Enum):
    """Types of evidence"""
    DATA = "data"  # Database data
    RULE = "rule"  # Policy/rule reference
    DOCUMENT = "document"  # Document citation
    CALCULATION = "calculation"  # Calculated result
    INFERENCE = "inference"  # AI inference
    HISTORY = "history"  # Historical pattern
    EXTERNAL = "external"  # External source


class EvidenceRecord(Base):
    """
    Evidence Record model for tracking reasoning
    Links recommendations to their supporting data
    """
    __tablename__ = "evidence_records"

    id = Column(Integer, primary_key=True, index=True)
    
    # Links
    action_id = Column(Integer, ForeignKey("agent_actions.id"), index=True)
    response_id = Column(Integer, index=True)  # Chat response ID
    plan_id = Column(Integer, ForeignKey("agent_plans.id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    # Evidence details
    evidence_type = Column(SQLEnum(EvidenceType), nullable=False)
    source = Column(String(255), nullable=False)  # Table name, document, rule ID
    source_detail = Column(Text)  # More specific source info
    
    # Content
    content = Column(JSON, nullable=False)  # The actual evidence data
    summary = Column(Text)  # Human-readable summary
    relevance = Column(Text)  # Why this is relevant
    
    # Assessment
    confidence = Column(Float, default=1.0)  # 0-1 confidence score
    weight = Column(Float, default=1.0)  # How much this contributed
    
    # Warnings and notes
    warnings = Column(JSON)  # Any warnings/caveats
    notes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Extra
    extra_data = Column(JSON)
    
    # Relationships
    action = relationship("AgentAction", backref="evidence")
    plan = relationship("AgentPlan", backref="evidence")
    user = relationship("User", backref="evidence_records")

    def __repr__(self):
        return f"<EvidenceRecord {self.id}: {self.evidence_type.value} from {self.source}>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "action_id": self.action_id,
            "response_id": self.response_id,
            "plan_id": self.plan_id,
            "user_id": self.user_id,
            "evidence_type": self.evidence_type.value if self.evidence_type else None,
            "source": self.source,
            "source_detail": self.source_detail,
            "content": self.content,
            "summary": self.summary,
            "relevance": self.relevance,
            "confidence": self.confidence,
            "weight": self.weight,
            "warnings": self.warnings,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "extra_data": self.extra_data,
        }

    @classmethod
    def from_database_query(cls, source_table: str, data: dict, 
                           summary: str, relevance: str = None,
                           action_id: int = None, user_id: int = None):
        """Factory for database query evidence"""
        return cls(
            action_id=action_id,
            user_id=user_id,
            evidence_type=EvidenceType.DATA,
            source=f"database:{source_table}",
            content=data,
            summary=summary,
            relevance=relevance,
            confidence=1.0
        )

    @classmethod
    def from_policy_rule(cls, rule_id: str, rule_text: str, 
                        application: str, action_id: int = None, user_id: int = None):
        """Factory for policy/rule evidence"""
        return cls(
            action_id=action_id,
            user_id=user_id,
            evidence_type=EvidenceType.RULE,
            source=f"policy:{rule_id}",
            content={"rule_text": rule_text, "application": application},
            summary=f"Áp dụng quy tắc: {rule_id}",
            relevance=application,
            confidence=1.0
        )

    @classmethod
    def from_document(cls, doc_name: str, excerpt: str, page: int = None,
                     relevance: str = None, confidence: float = 0.8,
                     action_id: int = None, user_id: int = None):
        """Factory for document citation evidence"""
        return cls(
            action_id=action_id,
            user_id=user_id,
            evidence_type=EvidenceType.DOCUMENT,
            source=f"document:{doc_name}",
            source_detail=f"Page {page}" if page else None,
            content={"excerpt": excerpt, "page": page},
            summary=f"Trích từ: {doc_name}",
            relevance=relevance,
            confidence=confidence
        )

    @classmethod
    def from_calculation(cls, calculation_type: str, inputs: dict, 
                        result: any, formula: str = None,
                        action_id: int = None, user_id: int = None):
        """Factory for calculation evidence"""
        return cls(
            action_id=action_id,
            user_id=user_id,
            evidence_type=EvidenceType.CALCULATION,
            source=f"calculation:{calculation_type}",
            content={
                "inputs": inputs,
                "result": result,
                "formula": formula
            },
            summary=f"Kết quả tính toán {calculation_type}: {result}",
            confidence=1.0
        )

    @classmethod
    def from_ai_inference(cls, reasoning: str, conclusion: str,
                         confidence: float, warnings: list = None,
                         action_id: int = None, user_id: int = None):
        """Factory for AI inference evidence"""
        return cls(
            action_id=action_id,
            user_id=user_id,
            evidence_type=EvidenceType.INFERENCE,
            source="ai_reasoning",
            content={
                "reasoning": reasoning,
                "conclusion": conclusion
            },
            summary=conclusion,
            confidence=confidence,
            warnings=warnings
        )
