"""
Evidence Service
Handles evidence tracking for agent actions and reasoning
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime
from typing import List, Optional, Dict, Any

from app.models.evidence import EvidenceRecord, EvidenceType


class EvidenceService:
    """Service for checking evidence of agent decisions"""

    def __init__(self, db: Session):
        self.db = db

    def create_evidence(
        self,
        evidence_type: EvidenceType,
        source: str,
        content: Dict,
        summary: str,
        confidence: float = 1.0,
        warnings: List[str] = None,
        action_id: int = None,
        user_id: int = None,
        response_id: int = None,
        relevance: str = None,
    ) -> EvidenceRecord:
        """Create a new evidence record"""
        evidence = EvidenceRecord(
            user_id=user_id,
            action_id=action_id,
            response_id=response_id,
            evidence_type=evidence_type,
            source=source,
            content=content,
            summary=summary,
            confidence=confidence,
            relevance=relevance,
            warnings=warnings or [],
        )
        self.db.add(evidence)
        self.db.commit()
        self.db.refresh(evidence)
        return evidence

    def get_evidence(self, evidence_id: int) -> Optional[EvidenceRecord]:
        """Get evidence by ID"""
        return self.db.query(EvidenceRecord).filter(EvidenceRecord.id == evidence_id).first()

    def get_action_evidence(self, action_id: int) -> List[EvidenceRecord]:
        """Get all evidence supporting a specific action"""
        return (
            self.db.query(EvidenceRecord)
            .filter(EvidenceRecord.action_id == action_id)
            .order_by(EvidenceRecord.confidence.desc())
            .all()
        )

    def get_response_evidence(self, response_id: int) -> List[EvidenceRecord]:
        """Get all evidence supporting a specific chat response"""
        return (
            self.db.query(EvidenceRecord)
            .filter(EvidenceRecord.response_id == response_id)
            .order_by(EvidenceRecord.confidence.desc())
            .all()
        )

    def get_user_evidence(
        self,
        user_id: int,
        evidence_type: Optional[EvidenceType] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[EvidenceRecord]:
        """Get evidence for a user"""
        query = self.db.query(EvidenceRecord).filter(EvidenceRecord.user_id == user_id)

        if evidence_type:
            query = query.filter(EvidenceRecord.evidence_type == evidence_type)

        return (
            query.order_by(EvidenceRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def search_evidence(
        self,
        query_text: str,
        limit: int = 20,
    ) -> List[EvidenceRecord]:
        """Search evidence by summary or source"""
        search_pattern = f"%{query_text}%"
        return (
            self.db.query(EvidenceRecord)
            .filter(
                or_(
                    EvidenceRecord.summary.ilike(search_pattern),
                    EvidenceRecord.source.ilike(search_pattern),
                )
            )
            .order_by(EvidenceRecord.created_at.desc())
            .limit(limit)
            .all()
        )

    def add_warning(self, evidence_id: int, warning: str) -> Optional[EvidenceRecord]:
        """Add a warning to an evidence record"""
        evidence = self.get_evidence(evidence_id)
        if not evidence:
            return None

        # Create a new list to ensure change tracking works
        current_warnings = list(evidence.warnings)
        if warning not in current_warnings:
            current_warnings.append(warning)
            evidence.warnings = current_warnings
            self.db.commit()
            self.db.refresh(evidence)
            
        return evidence
