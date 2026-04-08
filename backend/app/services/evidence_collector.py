"""
Evidence Collector - Citation and Confidence Tracking System
Tracks sources and confidence scores for agent reasoning
"""
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class EvidenceSource(str, Enum):
    """Types of evidence sources"""
    DATABASE = "database"
    RAG_DOCUMENT = "rag_document"
    CALCULATION = "calculation"
    USER_INPUT = "user_input"
    EXTERNAL_API = "external_api"
    INFERENCE = "inference"


@dataclass
class Evidence:
    """
    Evidence for a claim or reasoning step
    Tracks source, confidence, and citation details
    """
    source_type: EvidenceSource
    source_id: Optional[str] = None  # e.g., document_id, table_name, tool_name
    content: str = ""  # What the evidence says
    confidence: float = 1.0  # 0-1 confidence score
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)  # Additional context
    citation: str = ""  # Formatted citation string

    def format_citation(self) -> str:
        """Format evidence as citation"""
        if self.source_type == EvidenceSource.DATABASE:
            table = self.metadata.get("table", "database")
            return f"[Source: {table} query, {self.confidence*100:.0f}% confidence]"
        
        elif self.source_type == EvidenceSource.RAG_DOCUMENT:
            doc_name = self.metadata.get("document_name", "document")
            page = self.metadata.get("page")
            if page:
                return f"[Source: {doc_name}, page {page}, {self.confidence*100:.0f}% confidence]"
            return f"[Source: {doc_name}, {self.confidence*100:.0f}% confidence]"
        
        elif self.source_type == EvidenceSource.CALCULATION:
            tool = self.metadata.get("tool_name", "calculation")
            return f"[Source: {tool}, {self.confidence*100:.0f}% confidence]"
        
        elif self.source_type == EvidenceSource.USER_INPUT:
            return f"[Source: User statement, 100% confidence]"
        
        elif self.source_type == EvidenceSource.EXTERNAL_API:
            api = self.metadata.get("api_name", "external API")
            return f"[Source: {api}, {self.confidence*100:.0f}% confidence]"
        
        elif self.source_type == EvidenceSource.INFERENCE:
            return f"[Source: AI inference, {self.confidence*100:.0f}% confidence]"
        
        return f"[Source: {self.source_type.value}, {self.confidence*100:.0f}% confidence]"

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "source_type": self.source_type.value,
            "source_id": self.source_id,
            "content": self.content,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
            "citation": self.format_citation()
        }


class EvidenceCollector:
    """
    Collects and manages evidence during agent reasoning
    Wraps tool executions to capture evidence automatically
    """

    def __init__(self):
        self.evidence_stack: List[Evidence] = []

    def add_evidence(
        self,
        source_type: EvidenceSource,
        content: str,
        confidence: float = 1.0,
        source_id: str = None,
        metadata: Dict = None
    ) -> Evidence:
        """Add evidence to the collection"""
        evidence = Evidence(
            source_type=source_type,
            source_id=source_id,
            content=content,
            confidence=confidence,
            metadata=metadata or {}
        )
        self.evidence_stack.append(evidence)
        logger.debug(f"Added evidence: {evidence.format_citation()}")
        return evidence

    def add_database_evidence(
        self,
        table_name: str,
        query_description: str,
        result_count: int,
        confidence: float = 1.0
    ) -> Evidence:
        """Add evidence from database query"""
        return self.add_evidence(
            source_type=EvidenceSource.DATABASE,
            content=f"Query returned {result_count} results from {table_name}",
            confidence=confidence,
            source_id=table_name,
            metadata={
                "table": table_name,
                "query": query_description,
                "result_count": result_count
            }
        )

    def add_rag_evidence(
        self,
        document_id: str,
        document_name: str,
        chunk_text: str,
        similarity_score: float,
        page: Optional[int] = None
    ) -> Evidence:
        """Add evidence from RAG search"""
        return self.add_evidence(
            source_type=EvidenceSource.RAG_DOCUMENT,
            content=chunk_text,
            confidence=similarity_score,  # Similarity = confidence
            source_id=document_id,
            metadata={
                "document_id": document_id,
                "document_name": document_name,
                "page": page,
                "similarity": similarity_score
            }
        )

    def add_calculation_evidence(
        self,
        tool_name: str,
        calculation_description: str,
        result: Any,
        confidence: float = 1.0
    ) -> Evidence:
        """Add evidence from calculation"""
        return self.add_evidence(
            source_type=EvidenceSource.CALCULATION,
            content=f"{calculation_description} => {result}",
            confidence=confidence,
            source_id=tool_name,
            metadata={
                "tool_name": tool_name,
                "calculation": calculation_description,
                "result": str(result)
            }
        )

    def add_tool_evidence(
        self,
        tool_name: str,
        action_description: str,
        result: Dict,
        confidence: float = 0.95
    ) -> Evidence:
        """Add evidence from generic tool execution"""
        # Determine source type based on tool category
        if "query" in tool_name.lower() or "get" in tool_name.lower():
            source_type = EvidenceSource.DATABASE
        elif "calculate" in tool_name.lower():
            source_type = EvidenceSource.CALCULATION
        elif "rag" in tool_name.lower() or "search" in tool_name.lower():
            source_type = EvidenceSource.RAG_DOCUMENT
        else:
            source_type = EvidenceSource.EXTERNAL_API

        return self.add_evidence(
            source_type=source_type,
            content=action_description,
            confidence=confidence,
            source_id=tool_name,
            metadata={
                "tool_name": tool_name,
                "result_summary": str(result)[:200]  # Truncate
            }
        )

    def get_all_evidence(self) -> List[Evidence]:
        """Get all collected evidence"""
        return self.evidence_stack

    def get_citations(self) -> List[str]:
        """Get formatted citations for all evidence"""
        return [e.format_citation() for e in self.evidence_stack]

    def get_average_confidence(self) -> float:
        """Calculate average confidence across all evidence"""
        if not self.evidence_stack:
            return 0.0
        return sum(e.confidence for e in self.evidence_stack) / len(self.evidence_stack)

    def format_evidence_summary(self) -> str:
        """Format evidence as a summary string"""
        if not self.evidence_stack:
            return ""

        summary_parts = ["\n📚 **Evidence & Citations:**"]
        
        # Group by source type
        by_type: Dict[EvidenceSource, List[Evidence]] = {}
        for evidence in self.evidence_stack:
            by_type.setdefault(evidence.source_type, []).append(evidence)

        for source_type, evidences in by_type.items():
            summary_parts.append(f"\n**{source_type.value.title()}:**")
            for i, evidence in enumerate(evidences[:5], 1):  # Limit to 5 per type
                summary_parts.append(f"  {i}. {evidence.format_citation()}")
                if evidence.content and len(evidence.content) < 100:
                    summary_parts.append(f"     ↳ {evidence.content}")

        avg_confidence = self.get_average_confidence()
        summary_parts.append(f"\n*Average confidence: {avg_confidence*100:.0f}%*")

        return "\n".join(summary_parts)

    def to_dict(self) -> Dict:
        """Export evidence collection as dictionary"""
        return {
            "evidence": [e.to_dict() for e in self.evidence_stack],
            "total_count": len(self.evidence_stack),
            "average_confidence": self.get_average_confidence(),
            "citations": self.get_citations()
        }

    def clear(self):
        """Clear all evidence (for new reasoning session)"""
        self.evidence_stack.clear()


# Tool wrapper decorator to auto-collect evidence
def with_evidence_tracking(evidence_collector: EvidenceCollector):
    """
    Decorator to automatically collect evidence from tool executions
    
    Usage:
        @with_evidence_tracking(evidence_collector)
        async def my_tool(db, student_id):
            # ... tool logic
            return result
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            tool_name = func.__name__
            
            # Execute the tool
            result = await func(*args, **kwargs)
            
            # Collect evidence
            try:
                if isinstance(result, dict):
                    # Extract evidence hints from result
                    if result.get("error"):
                        # Error case - low confidence
                        evidence_collector.add_tool_evidence(
                            tool_name=tool_name,
                            action_description=f"{tool_name} execution failed",
                            result=result,
                            confidence=0.0
                        )
                    else:
                        # Success case
                        evidence_collector.add_tool_evidence(
                            tool_name=tool_name,
                            action_description=f"{tool_name} executed successfully",
                            result=result,
                            confidence=0.95
                        )
                elif result is not None:
                    # Non-dict result
                    evidence_collector.add_tool_evidence(
                        tool_name=tool_name,
                        action_description=f"{tool_name} returned {type(result).__name__}",
                        result={"value": str(result)},
                        confidence=0.95
                    )
            except Exception as e:
                logger.warning(f"Failed to collect evidence for {tool_name}: {e}")
            
            return result
        
        return wrapper
    return decorator


# Global instance for thread-local evidence collection
# In production, use contextvars for async safety
_current_evidence_collector: Optional[EvidenceCollector] = None


def get_current_evidence_collector() -> Optional[EvidenceCollector]:
    """Get the current evidence collector for this context"""
    return _current_evidence_collector


def set_current_evidence_collector(collector: Optional[EvidenceCollector]):
    """Set the evidence collector for this context"""
    global _current_evidence_collector
    _current_evidence_collector = collector


def create_evidence_collector() -> EvidenceCollector:
    """Create a new evidence collector and set as current"""
    collector = EvidenceCollector()
    set_current_evidence_collector(collector)
    return collector


def format_answer_with_evidence(answer: str, evidence_collector: EvidenceCollector) -> str:
    """
    Format final answer with evidence citations
    
    Args:
        answer: The agent's answer
        evidence_collector: Collector with evidence
        
    Returns:
        Formatted answer with citations
    """
    if not evidence_collector or not evidence_collector.evidence_stack:
        return answer

    # Add evidence summary at the end
    evidence_summary = evidence_collector.format_evidence_summary()
    
    return f"{answer}\n\n{evidence_summary}"
